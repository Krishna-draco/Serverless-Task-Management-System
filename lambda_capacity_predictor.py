import numpy as np
import pandas as pd
from scipy.stats import linregress
from datetime import datetime, timedelta
import math
import boto3
import json
import os 

# --- Configuration (These are constants in the Lambda environment) ---
# Set the default table name to CommentsTable, as seen in the user's screenshot.
TABLE_NAME = os.environ.get('DYNAMODB_TABLE_NAME', 'CommentsTable') 
MAX_FREE_CAPACITY = 25
HISTORY_HOURS = 168 # 7 days of hourly data
SMOOTHING_WINDOW_SIZE = 5 
FUTURE_PREDICTION_HOURS = (SMOOTHING_WINDOW_SIZE - 1) // 2 

dynamodb_client = boto3.client('dynamodb')

def generate_mock_data(start_date, hours=HISTORY_HOURS, max_cap=MAX_FREE_CAPACITY):
    """
    Generates mock data where the end of the 7-day cycle is purposefully high, 
    simulating a weekly peak to ensure the prediction correctly scales up.
    """
    timestamps = [start_date + timedelta(hours=i) for i in range(hours)]
    time_indices = np.arange(hours)

    # 1. Base cyclical pattern (peaks later in the week and later in the day)
    weekly_trend_factor = (time_indices / hours) ** 2  
    daily_cycle = np.sin(time_indices * (2 * np.pi / 24)) * 0.5 + 0.5 

    base_usage = daily_cycle * (0.5 + weekly_trend_factor * 0.5)
    
    # Configuration for high prediction (pushes closer to 25 at the end)
    rcu_factor = 30 
    wcu_factor = 20 
    rcu_base_offset = 3
    wcu_base_offset = 1

    # Generate RCU
    rcu_noise = np.random.normal(0, 1.5, hours)
    rcu_usage = (base_usage * rcu_factor + rcu_base_offset) + rcu_noise
    rcu_usage = np.clip(rcu_usage, 1, max_cap)
    rcu_usage = np.round(rcu_usage).astype(int)

    # Generate WCU
    wcu_noise = np.random.normal(0, 1.0, hours)
    wcu_usage = (base_usage * wcu_factor + wcu_base_offset) + wcu_noise
    wcu_usage = np.clip(wcu_usage, 1, max_cap)
    wcu_usage = np.round(wcu_usage).astype(int)

    data = pd.DataFrame({
        'Timestamp': timestamps,
        'TimeIndex': time_indices,
        'RCU_Usage': rcu_usage,
        'WCU_Usage': wcu_usage
    })
    return data

def run_linear_regression(df, metric_col):
    """Runs Linear Regression and returns slope, intercept, and R-squared."""
    X = df['TimeIndex'].values
    Y = df[metric_col].values
    slope, intercept, r_value, _, _ = linregress(X, Y)
    return slope, intercept, r_value**2

def predict_and_smooth(df, metric_col, current_time_index):
    """
    Calculates the recommended capacity using linear regression prediction and smoothing.
    """
    slope, intercept, r_squared = run_linear_regression(df, metric_col)
    
    # Determine indices for smoothing window
    history_needed = SMOOTHING_WINDOW_SIZE - (FUTURE_PREDICTION_HOURS + 1)
    history_lookback = current_time_index - history_needed
    
    actual_indices = np.arange(history_lookback, current_time_index) 
    prediction_indices = np.arange(current_time_index, current_time_index + FUTURE_PREDICTION_HOURS + 1)
    
    # Gather actual history
    actual_usage = df[metric_col].iloc[actual_indices].tolist()
    
    # Predict future points
    predicted_usage = [slope * idx + intercept for idx in prediction_indices]

    # Combine and smooth
    all_points = actual_usage + predicted_usage
    smoothed_average = np.mean(all_points)
    
    # Cap and round up for provisioning
    recommended_capacity = min(MAX_FREE_CAPACITY, math.ceil(smoothed_average))
    
    return recommended_capacity, r_squared, smoothed_average


def update_dynamodb_capacity(recommended_rcu, recommended_wcu):
    """
    Calls the DynamoDB API to update the table's provisioned capacity.
    """
    # CRITICAL CHECK: Ensure table name is available before proceeding
    if not TABLE_NAME or TABLE_NAME == 'YourDynamoDBTableName':
        print("ERROR: DYNAMODB_TABLE_NAME is not configured. Cannot update capacity.")
        return False
        
    print(f"Attempting to update table {TABLE_NAME}...")
    
    if recommended_rcu > MAX_FREE_CAPACITY or recommended_wcu > MAX_FREE_CAPACITY:
         print(f"FATAL: Recommended capacity ({recommended_rcu} RCU, {recommended_wcu} WCU) exceeds Free Tier limit. Skipping update.")
         return False

    try:
        response = dynamodb_client.update_table(
            TableName=TABLE_NAME,
            ProvisionedThroughput={
                'ReadCapacityUnits': recommended_rcu,
                'WriteCapacityUnits': recommended_wcu
            }
        )
        print("--- SUCCESS ---")
        print(f"Provisioned Capacity set to: RCU={recommended_rcu}, WCU={recommended_wcu}")
        return True

    except Exception as e:
        print(f"ERROR: Failed to update DynamoDB capacity for table {TABLE_NAME}. Details: {e}")
        return False


def lambda_handler(event, context):
    """
    The main entry point for the AWS Lambda function.
    """
    start_date = datetime.now() - timedelta(days=7)
    current_time_index = HISTORY_HOURS
    
    # 1. Generate Mock Data (Simulate fetching 7 days of CloudWatch data)
    df_history = generate_mock_data(start_date)
    
    # 2. Analyze and Recommend RCU
    rcu_rec, rcu_r2, rcu_avg = predict_and_smooth(df_history, 'RCU_Usage', current_time_index)

    # 3. Analyze and Recommend WCU
    wcu_rec, wcu_r2, wcu_avg = predict_and_smooth(df_history, 'WCU_Usage', current_time_index)
    
    print(f"Prediction Complete for {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"RCU Prediction (R²={rcu_r2:.4f}): Average={rcu_avg:.2f}, Recommended={rcu_rec}")
    print(f"WCU Prediction (R²={wcu_r2:.4f}): Average={wcu_avg:.2f}, Recommended={wcu_rec}")

    # 4. Update DynamoDB Capacity
    update_success = update_dynamodb_capacity(rcu_rec, wcu_rec)
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'DynamoDB capacity update attempt complete.',
            'rcu_recommended': rcu_rec,
            'wcu_recommended': wcu_rec,
            'update_success': update_success
        })
    }

# Serverless Task Management System

This repository contains a Serverless Task Management System built with AWS SAM, Node.js (Express-style routing), and serverless Lambdas. The project provides user auth, task creation, file upload/download presigned URLs, and a simple UI.

## Quick start

- Install dependencies: `npm install`
- Start locally (if applicable): `node server.js` or use SAM for Lambda emulation.
- Deploy with SAM: configure `samconfig.toml` and run `sam deploy`.

## Top-level files

- `package.json`: Node project metadata and scripts.
- `server.js`: Local Express-like server that mounts routes and renders views.
- `template.yaml`: AWS SAM template for Lambda functions, API Gateway, and other resources.
- `samconfig.toml`: SAM CLI configuration used for deployments.
- `README.md`: This file.

## Directories and files (file-by-file)

- `middleware/`
  - `auth.js`: Express middleware for protecting routes and checking authentication.

- `Predictive Scaling Algo/`
  - `lambda_capacity_predictor.py`: Python script that implements a predictive capacity algorithm (separate utility for scaling decisions).

- `public/`
  - `css/style.css`: Static stylesheet for the UI.
  - `js/script.js`: Client-side JavaScript used by the web pages.

- `routes/`
  - `auth.js`: Route handlers for authentication endpoints (login, logout, register flows exposed to the web server).
  - `pages.js`: Handlers for rendering pages (home, dashboard, forms).
  - `tasks.js`: HTTP routes for task list, create, edit, delete operations (server-side endpoints).

- `src/`
  - `auth/`
    - `login.js`: Lambda or controller for login logic.
    - `register.js`: Lambda or controller for user registration.
  - `tasks/`
    - `createTask.js`: Lambda function to create a task record.
    - `presignDownload.js`: Lambda to generate presigned URLs for downloading task files.
    - `presignUpload.js`: Lambda to generate presigned URLs for uploading task files.
  - `users/`
    - `getAllUsers.js`: Lambda to list users (admin-facing or internal API).
    - `getProfile.js`: Lambda to return authenticated user's profile.

- `utils/`
  - `tasksStore.js`: Helper for interacting with the data layer (in-memory store, database wrapper, or DynamoDB access).

- `views/` (EJS templates)
  - `home.ejs`: Landing page.
  - `dashboard.ejs`: User dashboard showing tasks and stats.
  - `view-tasks.ejs`: Page listing tasks.
  - `create-task.ejs`: Form to create a task.
  - `edit-task.ejs`: Edit task form.
  - `task-detail.ejs`: Detailed view of a single task.
  - `task-files.ejs`: File attachments UI for tasks.
  - `login.ejs`, `register.ejs`, `error.ejs`: Auth and error pages.
  - `partials/header.ejs`, `partials/footer.ejs`: Shared layout pieces.

## How the pieces fit together

- The web server (`server.js`) mounts `routes/*` to serve pages and call the `src/` controllers where serverless functions are mirrored.
- The `src/` folder contains the Lambda-compatible handlers; they can be wired into `template.yaml` as separate functions for deployment.
- `utils/tasksStore.js` centralizes data access so both local server routes and Lambdas can share logic.
- `middleware/auth.js` protects pages and API routes, verifying sessions or tokens before allowing access.

## Development notes

- To test Lambda handlers locally, either invoke them directly (node) or use SAM CLI (`sam local start-api`).
- Presigned upload/download handlers assume an S3 bucket configured in `template.yaml` or environment variables.
- Review `template.yaml` for environment variable names, IAM roles, and resource names before deploying.

## Next steps / TODOs

- Add a `CONTRIBUTING.md` with development guidelines.
- Add unit tests for `utils/tasksStore.js` and Lambda handlers.
- Document environment variables and required AWS resources (S3 bucket, DynamoDB table).

If you want, I can expand any section (examples, deployment steps, or add badges). Which parts would you like me to detail next?

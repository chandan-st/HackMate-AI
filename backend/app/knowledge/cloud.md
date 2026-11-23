# Cloud & DevOps Guide: Git, CI/CD, Render, AWS

## Git workflow for hackathon teams
Create one GitHub repo (monorepo with /frontend and /backend). Protect main; everyone works on feature branches (`git checkout -b feat/login`), pushes and opens small pull requests. Pull often (`git pull --rebase origin main`) to reduce merge conflicts. Add a .gitignore for node_modules, .venv, .env and build output. Commit a .env.example documenting required variables.

## Environment configuration
Never commit secrets. Read configuration from environment variables (python-dotenv in the backend, VITE_ variables in the frontend). Keep separate values for development and production: database URL, JWT secret, LLM API key, CORS origins and the frontend's API base URL.

## CI with GitHub Actions
Add .github/workflows/ci.yml that runs on pull_request: check out code, set up Python (`actions/setup-python`) and Node (`actions/setup-node`), install dependencies, then run linters and tests (`pytest`, `npm run build`). A failing build blocks the merge so main always stays deployable.

## Deploying to Render (simplest option)
Backend: create a Web Service from the repo, root directory `backend`, build command `pip install -r requirements.txt`, start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Add a Render PostgreSQL database and set DATABASE_URL. Frontend: create a Static Site, root `frontend`, build `npm install && npm run build`, publish directory `dist`, and set VITE_API_URL to the backend URL. Add a rewrite rule `/* -> /index.html` for client-side routing.

## Deploying to AWS
Common hackathon options: Elastic Beanstalk or App Runner for the FastAPI backend, RDS for PostgreSQL, S3 + CloudFront for the static React build. Use IAM users with least privilege and store secrets in environment variables or AWS Secrets Manager. Watch the free-tier limits.

## Running without containers
Platform services like Render and Elastic Beanstalk build Python and Node apps directly from source, so containers are optional. Pin dependency versions in requirements.txt and package-lock.json so builds are reproducible.

## Health checks and monitoring
Expose GET /api/health returning 200. Configure the platform's health check to use it. Check logs in the platform dashboard when a deploy fails. Keep a backup: a recorded demo video and screenshots in case the live demo has network problems.

## Common deployment bugs
- App binds to 127.0.0.1 or a fixed port: bind to 0.0.0.0 and use the $PORT variable.
- Frontend calls localhost in production: set the production API URL at build time.
- CORS errors after deploy: add the deployed frontend origin to the backend's allowed origins.
- WebSockets fail behind HTTPS: use wss:// instead of ws://.
- Database SSL errors: append `?sslmode=require` to the Postgres URL when the provider needs it.

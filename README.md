# FoodSphere

A demo food ordering app. React + FastAPI + PostgreSQL.

## Run it on your laptop (PowerShell)

Start Docker Desktop first. All commands start in the project folder.

Database:

    docker compose up -d

Backend (keep this window open):

    cd backend
    .venv\Scripts\alembic upgrade head
    .venv\Scripts\python -m app.seed
    .venv\Scripts\uvicorn app.main:app --reload --port 8002

Frontend (in a second window):

    cd frontend
    npm run dev

Open http://localhost:5173 (connection status: http://localhost:5173/status)

## Tests

With the database running:

    cd backend
    .venv\Scripts\python -m pytest

## First-time setup on a new computer

Copy `.env.example` to `.env` and replace every `change-me`. Then:

    cd backend
    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    cd ..\frontend
    npm install

Manual test cases are in `TESTING.md`.

Deploying to a server is described in `DEPLOY.md`.

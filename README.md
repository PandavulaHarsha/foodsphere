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

## Restaurant and admin accounts

Everyone who signs up on the website is a customer. Restaurant owners and admins are created by command, and you are asked for the password:

```
cd backend
.venv\Scripts\python.exe -m app.make_user --role owner --email owner@example.com --name "Ravi" --restaurant "Tiffin Tales"
.venv\Scripts\python.exe -m app.make_user --role admin --email admin@example.com --name "Admin"
```

Orders for a restaurant with an owner wait for the owner to accept them. Other orders move forward on a timer. Five wrong passwords block that email from logging in for 15 minutes.

## Partner sign-up and the admin panel

A restaurant owner registers at `/partner`. Customers see the restaurant only after an admin approves it and it has at least one dish. The admin pages (`/admin`) approve or reject restaurants, take one off the site, create an owner login for a restaurant that has none, manage coupons, and show orders and totals.

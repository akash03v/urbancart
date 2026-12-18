# UrbanCart

UrbanCart is a portfolio e-commerce application with a Next.js frontend and a FastAPI backend.

This repository currently contains the project foundation: both apps start, FastAPI talks to PostgreSQL, and the Next.js home page shows live backend and database status.

## Prerequisites

- macOS Apple Silicon
- Node.js and npm
- Python 3.13
- PostgreSQL 17 running locally

## Database

PostgreSQL should already be running. The local development database is `urbancart`, owned by the application role `urbancart_app`.

Credentials live only in `backend/.env`. Copy `backend/.env.example` to `backend/.env` and fill in the real values. Never commit `.env` files.

## Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then edit DATABASE_URL with local credentials
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Useful URLs:

- API health: http://localhost:8000/api/v1/health
- Database readiness: http://localhost:8000/api/v1/health/ready
- OpenAPI docs: http://localhost:8000/docs

Run backend tests:

```bash
cd backend
source .venv/bin/activate
pytest
```

## Frontend

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open http://localhost:3000 to see live FastAPI and PostgreSQL status.

Frontend checks:

```bash
cd frontend
npm run lint
npm run build
```

## Repository layout

```text
urbancart/
  backend/     FastAPI modular monolith
  frontend/    Next.js App Router app
  docs/        Planning documents
```

Next.js calls FastAPI REST APIs. FastAPI is the only application that connects to PostgreSQL.

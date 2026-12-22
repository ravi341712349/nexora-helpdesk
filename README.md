# Nexora Helpdesk

Nexora is a help desk application for managing customer support tickets. It includes a React web client and a FastAPI service backed by PostgreSQL.

## Features

- Separate customer, support agent, and administrator workflows
- Ticket creation, assignment, status changes, priorities, and SLA tracking
- Customer replies and staff-only internal notes
- File attachments and ticket activity history
- Role-based access control and JWT authentication
- Dashboards and support analytics

## Technology

- **Frontend:** React 18, Vite, React Router
- **Backend:** Python, FastAPI, SQLAlchemy 2, Alembic
- **Database:** PostgreSQL 16
- **Tests:** pytest

## Requirements

- Python 3.10 or later
- Node.js 18.x or 20+
- Docker Desktop with Docker Compose, or a local PostgreSQL installation

## Run locally

The commands below use PowerShell and assume you start in the repository root.

### 1. Start PostgreSQL

With Docker Desktop running:

```powershell
docker compose up -d
```

This starts the development database on port `5432` and the test database on port `5433`.

### 2. Configure and run the backend

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

The seed command creates local demo users, categories, and tickets. It can be run again safely.

### 3. Run the frontend

Open a second terminal at the repository root:

```powershell
Set-Location frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

Open the frontend at [http://localhost:5173](http://localhost:5173). The API runs at [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Demo accounts

These accounts are created by `python -m app.seed`. They are for local development only.

| Role | Email | Password |
| --- | --- | --- |
| Administrator | `admin@nexora.io` | `Admin1234!` |
| Support agent | `marcus.chen@nexora.io` | `Agent1234!` |
| Customer | `david.kim@acmecorp.com` | `Customer1234!` |

## API and tests

- Health: `GET /health`
- Database readiness: `GET /health/ready`
- Interactive API documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)
- API routes are served under `/api/v1`.

Run the backend tests from the `backend` directory:

```powershell
pytest
```

## Configuration and security

Backend settings are read from `backend/.env`; frontend settings are read from `frontend/.env`. Use the tracked `.env.example` files as templates. The frontend API URL can be changed with `VITE_API_BASE_URL`.

The database passwords and signing key in the example configuration are development values. Set unique credentials and a strong `SECRET_KEY` before deploying, and do not use the seeded demo accounts outside local development. Real `.env` files, local databases, uploads, and common private-key files are excluded by `.gitignore`.

## Project layout

```text
backend/    FastAPI application, migrations, and tests
frontend/   React application
docker-compose.yml
```

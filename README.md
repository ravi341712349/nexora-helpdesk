# Nexora: Enterprise Helpdesk & Ticket Management System

Production-style B2B SaaS helpdesk and ticket resolution platform built with **React**, **FastAPI**, **SQLAlchemy 2.0**, **Alembic**, and **PostgreSQL**.

---

## Key Features

- **Role-Based Access Control (RBAC)** — Distinct portals and strict backend enforcement for **Admin**, **Support Agent**, and **Customer** roles.
- **JWT Authentication & Security** — `bcrypt` password hashing (per-password salt), HS256 JWT tokens with expiration checks, object-level authorization, security headers, and strict internal-note isolation.
- **Ticket Lifecycle Engine** — Validated state machine:
  `NEW → OPEN → IN_PROGRESS → WAITING_FOR_CUSTOMER → RESOLVED → CLOSED`
  (plus eligible `RESOLVED → OPEN` reopen window, automatic `NEW → OPEN` on assignment, and automatic `WAITING_FOR_CUSTOMER → IN_PROGRESS` on customer reply).
- **Communication & Audit Trail** — Public customer-agent threads, staff-only internal notes (strictly excluded from customer responses and customer activity feeds), validated file attachments with authorized download endpoints, and transactional activity logs.
- **Server-Side Search, Filtering, Sorting & Pagination** — Executed directly in SQL against indexed columns (ticket number, subject, status, priority, category, assigned agent, overdue SLA, creation date range).
- **Live PostgreSQL-Backed Dashboards & Analytics** — Zero hardcoded metrics; real aggregations for SLA compliance, 14-day created/resolved volume, status/priority/category breakdowns, and agent resolution performance.

---

## Architecture

```text
enterprise one/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app factory, CORS, security headers, error handling
│   │   ├── seed.py              # Idempotent sample data seeder
│   │   ├── core/                # config, database, security, logging, exceptions
│   │   ├── models/              # Normalized SQLAlchemy ORM models (6 tables + enums)
│   │   ├── schemas/             # Pydantic v2 request/response contracts
│   │   ├── api/                 # Versioned REST routers (/api/v1/*)
│   │   ├── services/            # Transactional business logic layer
│   │   ├── repositories/        # SQLAlchemy query layer
│   │   ├── dependencies/        # JWT auth & role-permission dependencies
│   │   └── utils/               # Pagination, validators, SLA & ticket numbering
│   ├── alembic/                 # Alembic environment & initial PostgreSQL migration
│   ├── tests/                   # Pytest unit & integration tests
│   ├── uploads/                 # Validated UUID-named attachment storage
│   ├── requirements.txt
│   ├── pytest.ini
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── styles/              # Design tokens, base reset, SaaS component styles
│   │   ├── components/          # AppShell, TicketTable, Badges, Modal, ConfirmDialog, Toast
│   │   ├── pages/               # Public, Customer, Agent, and Admin views
│   │   ├── services/            # Fetch API client & endpoint wrappers
│   │   ├── context/             # AuthContext session management
│   │   ├── routes/              # Role-guarded ProtectedRoute
│   │   └── utils/               # Date, file size, enum formatting
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── .env.example
├── docker-compose.yml           # Local PostgreSQL 16 (dev: 5432, test: 5433)
└── README.md
```

---

## Database Schema (PostgreSQL)

1. `users` — accounts, bcrypt password hashes, `user_role` enum (`ADMIN`, `AGENT`, `CUSTOMER`), active flag, timestamps
2. `ticket_categories` — name, slug, default SLA hours, active flag
3. `tickets` — unique `ticket_number` (`NX-YYYY-NNNNN`), foreign keys, `ticket_priority` & `ticket_status` enums, `due_at`, `resolved_at`, `closed_at`, `reopened_count`, composite indexes
4. `ticket_messages` — threaded replies + `is_internal` flag indexed with `ticket_id`
5. `ticket_activity_logs` — immutable audit history of creations, assignments, status/priority/category changes, replies, uploads, and reopens
6. `ticket_attachments` — metadata and UUID-based storage paths with size/extension validation

---

## Local Setup (Windows PowerShell)

Copy the example environment files for local use, and never commit real credentials, API keys, or `.env` files. Environment files are ignored by Git; only `.env.example` templates are tracked. The values in the examples and Docker Compose are for local development only—use unique, strong secrets in production. If a real credential was ever committed, rotate it; deleting it in a later commit does not remove it from Git history.

### 1. Start PostgreSQL

**Option A — Docker Desktop (recommended on Windows):**
```powershell
docker compose up -d
```
This starts:
- Dev database: `postgresql+psycopg2://nexora:nexora_dev_password@localhost:5432/nexora`
- Test database: `postgresql+psycopg2://nexora:nexora_dev_password@localhost:5433/nexora_test`

**Option B — Native PostgreSQL:**
Create databases `nexora` and `nexora_test`, then update `DATABASE_URL` and `TEST_DATABASE_URL` in `backend/.env`.

### 2. Backend Setup, Migrations & Seed Data

```powershell
cd "backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env

# Run Alembic migrations against PostgreSQL
.\.venv\Scripts\alembic.exe upgrade head

# Seed realistic enterprise demo accounts, categories, and tickets (idempotent)
.\.venv\Scripts\python.exe -m app.seed

# Start FastAPI server
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

Verify:
- Health check: `http://127.0.0.1:8000/health`
- DB readiness: `http://127.0.0.1:8000/health/ready`
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### 3. Frontend Setup

```powershell
cd "frontend"
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173`.

---

## Demo Accounts (after running `python -m app.seed`)

| Role | Email | Password |
|------|-------|----------|
| Admin | `admin@nexora.io` | `Admin1234!` |
| Support Agent | `marcus.chen@nexora.io` | `Agent1234!` |
| Support Agent | `priya.nair@nexora.io` | `Agent1234!` |
| Customer | `david.kim@acmecorp.com` | `Customer1234!` |
| Customer | `sarah.jenkins@northstar.io` | `Customer1234!` |
| Customer | `omar.farooq@veridian.co` | `Customer1234!` |

---

## Running Tests (Pytest)

```powershell
cd "backend"
.\.venv\Scripts\pytest.exe
```

If PostgreSQL is reachable at `TEST_DATABASE_URL`, integration tests run directly against it. When PostgreSQL is offline, `tests/conftest.py` automatically falls back to an isolated in-memory SQLite database so every auth, RBAC, lifecycle, messaging, internal-note, upload, and analytics test stays runnable without touching dev data.

To verify Alembic PostgreSQL SQL output offline:
```powershell
.\.venv\Scripts\alembic.exe upgrade head --sql
```

---

## Primary API Endpoints (`/api/v1`)

- **Auth**: `POST /auth/register`, `POST /auth/login`, `GET /auth/me`
- **Users**: `GET /users/me`, `PATCH /users/me`
- **Categories**: `GET /categories`, `POST /categories`, `PATCH /categories/{id}`
- **Tickets**: `POST /tickets`, `GET /tickets`, `GET /tickets/{id}`, `PATCH /tickets/{id}`, `PATCH /tickets/{id}/status`, `PATCH /tickets/{id}/assign`, `POST /tickets/{id}/reopen`
- **Attachments**: `POST /tickets/{id}/attachments`, `GET /tickets/{id}/attachments/{attachment_id}/download`
- **Messages**: `GET /tickets/{id}/messages`, `POST /tickets/{id}/messages`
- **Dashboards**: `GET /dashboard/customer`, `GET /dashboard/agent`
- **Admin**: `GET /admin/dashboard`, `GET /admin/analytics`, `GET /admin/users`, `PATCH /admin/users/{id}`, `GET /admin/agents`, `POST /admin/agents`

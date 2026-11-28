# Order Tracking & Returns MVP

A portfolio MVP where shoppers track an order and request a return **without logging in** (order number + phone), see a **calculated refund** before confirming, and follow one timeline from placement to refund. Sellers get an admin panel to move orders forward and decide on returns.

| Doc | What it covers |
| --- | --- |
| Discovery notes | Pain points and problem statement |
| PRD | User stories (CT, CR, AD), business rules, refund formula, status flows |
| HLD | Architecture, modules, data model, API design, key flows |
| Backlog & Sprint 1 | Prioritised backlog (B-01 … B-32) and the Sprint 1 plan |

## Tech stack

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2, PostgreSQL 16
- **Frontend:** React 19, Vite, TypeScript, React Router, TanStack Query, Tailwind CSS
- **Tooling:** uv, Ruff, pytest, Testcontainers, Docker Compose, GitHub Actions

## Project layout

```
backend/
  app/
    main.py        FastAPI app: CORS, error handlers, routers
    core/          settings (config.py), error format (errors.py), clock
    db/            engine, session, Base for models
    api/v1/        routers (ping + health so far)
    auth/          admin login, JWT, guest token
    orders/        lookup, detail, status changes   (OrderStatus state machine)
    returns/       eligibility, requests, queue     (ReturnStatus state machine)
    refund/        refund calculator (pure functions, no DB)
    audit/         status history
  alembic/         database migrations (first one comes in B-03)
  tests/           pytest tests
frontend/
  src/api/         fetch wrapper with the ApiError type
  src/pages/       Track, Order detail, Admin login
docker-compose.yml          Postgres (and optionally the backend)
.github/workflows/ci.yml    Lint + test on every push
```

## Run it locally

Prerequisites: Python 3.12+, [uv](https://docs.astral.sh/uv/), Node 22+, Docker.

```bash
# 1. Start Postgres
docker compose up -d db

# 2. Start the backend (http://localhost:8000)
cd backend
uv sync                      # creates .venv and installs everything
uv run alembic upgrade head  # applies migrations (none yet until B-03)
uv run fastapi dev app/main.py

# 3. Start the frontend (http://localhost:5173), in another terminal
cd frontend
npm install
npm run dev
```

The footer of the web app shows a green dot when the frontend can reach the backend.

Useful URLs:

- Swagger UI: http://localhost:8000/docs
- Health (checks the database): http://localhost:8000/api/v1/health
- Ping: http://localhost:8000/api/v1/ping

To run Postgres **and** the backend in Docker: `docker compose --profile full up --build`.

No uv? Use plain pip: `python -m venv .venv && source .venv/bin/activate && pip install fastapi "uvicorn[standard]" pydantic-settings sqlalchemy "psycopg[binary]" alembic pytest httpx2 ruff "testcontainers[postgres]"`.

## Tests and lint

```bash
cd backend
uv run ruff check . && uv run ruff format --check .
uv run pytest                 # integration tests skip automatically if Docker isn't running
uv run pytest -m integration  # only the real-Postgres tests

cd ../frontend
npm run lint && npm run build
```

## Configuration

Copy `backend/.env.example` to `backend/.env` to override defaults.

| Variable | Default | Used for |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://ordertrack:ordertrack@localhost:5432/ordertrack` | Database connection |
| `CORS_ALLOWED_ORIGINS` | `["http://localhost:5173"]` | Frontend origins allowed to call the API (JSON list) |
| `PORT` (Docker only) | `8000` | Backend port |
| `VITE_API_BASE_URL` (frontend) | `/api/v1` via the dev proxy | Backend URL for a deployed frontend build |

## Adding a migration (from B-03 on)

```bash
cd backend
# 1. Add SQLAlchemy models and import them in alembic/env.py
# 2. Generate and review the migration, then apply it
uv run alembic revision --autogenerate -m "create tables"
uv run alembic upgrade head
```

## What's next (Sprint 1)

B-02 CI is already in place; next are B-03 schema migration, B-04 seed data, B-05 order state machine, B-07 guest lookup, B-08 rate limiting and B-09 order detail. TODO comments in the code point at the backlog IDs.

# Order Tracking & Returns MVP

A portfolio MVP of the post-purchase side of a single-brand online store, modelled on how Amazon, Myntra and Nykaa work:

- Customers sign in with a **phone OTP** and see every order, split into **shipments** with courier tracking timelines.
- A (simulated) **courier sends signed webhook events**: picked up, in transit, out for delivery, delivered, failed attempts and return to origin.
- Customers **return** items within 7 days of delivery, see the **calculated refund** first, and choose **original payment or store credit** (exchanges are planned for a later version).
- Return pickups travel as **reverse shipments**; refunds go through a (simulated) **payment gateway** with safe retries.
- Every status change sends a **notification** through an outbox and a background worker.
- An admin panel creates test orders, packs shipments, simulates courier events, accepts or rejects returns and retries failed refunds.

## Documents

Kept up to date with the code: every pull request ticks "docs updated" in its template, and each release adds a CHANGELOG entry.

| Document | What it covers | Where |
| --- | --- | --- |
| PRD | Final MVP scope, user stories (CU, PU, CR, AD), business rules, refund formula, status flows, NFRs | Project docs (Claude) |
| HLD | Architecture, modules, schema, API with real examples, key flows, security, decisions, risks | Project docs (Claude) |
| Test report | 95 tests by area, NFR compliance, hidden NFRs, performance and accessibility results, defects | Project docs (Claude) |
| Deployment & release strategy | Blue-green releases, expand-and-contract migrations, rollback plan, release checklist | Project docs (Claude) |
| Handover & runbook | How to run, operate and extend the system; known issues; who owns what | Project docs (Claude) |
| Closure report | Goals against results, metrics, lessons learned, next steps | Project docs (Claude) |
| AI usage note | How AI was used and how its output was checked | Project docs (Claude) |
| Backlog and 6-day plan | Every backlog item with its day and status | Project docs (Claude) |
| Demo click-path script | The 3-minute demo, step by step, with fallbacks | Project docs (Claude) |
| [HANDOVER](HANDOVER.md) | Start here if you are taking over the project: checklist, setup, key decisions, common problems, remaining work | This repo |
| [Code walkthrough](docs/code-walkthrough.md) | How the code fits together, day by day, with Swagger and click paths | This repo |
| [CHANGELOG](CHANGELOG.md) | What changed in each version | This repo |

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
    auth/          phone OTP login, customer and admin JWTs
    customers/     customer profile, store credit
    catalog/       products, variants, stock
    orders/        orders, cancellation, status rollup     (OrderStatus)
    shipping/      shipments, courier webhook, simulator   (ShipmentStatus)
    returns/       returns and exchanges, eligibility      (ReturnStatus)
    refund/        refund calculator (pure functions, no DB)
    payments/      refunds, fake payment gateway, retries  (RefundStatus)
    notifications/ outbox, templates, worker.py
    audit/         status history
  alembic/         database migrations (first one comes in B-03)
  tests/           pytest tests
frontend/
  src/api/         fetch wrapper with the ApiError type
  src/pages/       Login, Your orders, Order detail, Track a parcel, Admin login
docker-compose.yml          Postgres (and optionally the backend and worker)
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
uv run alembic upgrade head  # creates the 18 tables
uv run python -m scripts.seed --reset   # demo data: Priya's week (run again before each demo)
uv run fastapi dev app/main.py

# 3. Optional: start the notification worker, in another terminal
cd backend
uv run python -m app.notifications.worker

# 4. Start the frontend (http://localhost:5173), in another terminal
cd frontend
npm install
npm run dev
```

Open two windows:

- **Customer:** http://localhost:5173. Sign in as Priya with `9876543210`; in demo mode the code is shown on screen.
- **Admin:** an incognito/private window at http://localhost:5173/admin/login, email `admin@demo.store`, password from `DEMO_ADMIN_PASSWORD` in `backend/.env` (or the line the seed prints).

The footer shows a green dot when the frontend can reach the backend. Customer screens refresh every few seconds, so courier events you send from the admin window appear by themselves.

Useful URLs:

- Swagger UI: http://localhost:8000/docs
- Health (checks the database): http://localhost:8000/api/v1/health
- Ping: http://localhost:8000/api/v1/ping

To run Postgres, the backend **and** the worker in Docker: `docker compose --profile full up --build`.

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
| `DEMO_MODE` | `false` | Return the OTP from the API and show it on the login screen (no real SMS) |
| `JWT_SECRET` | random at each start | Signs customer and admin tokens; set your own so logins survive restarts |
| `COURIER_WEBHOOK_SECRET` | random at each start | Checks the HMAC signature on courier events |
| `DEMO_ADMIN_PASSWORD` | random, printed by the seed | Password of the demo admin |
| `CUSTOMER_TOKEN_HOURS` / `ADMIN_TOKEN_HOURS` | `24` / `8` | Token lifetimes |
| `MAX_DELIVERY_ATTEMPTS` / `REFUND_MAX_RETRIES` | `3` / `3` | Failed deliveries before return to origin; gateway retries |
| `GATEWAY_FAILURE_RATE` | `0.0` | Share of fake-gateway refund calls that fail, to demo retries |
| `PORT` (Docker only) | `8000` | Backend port |
| `VITE_API_BASE_URL` (frontend) | `/api/v1` via the dev proxy | Backend URL for a deployed frontend build |

## Demo data

`uv run python -m scripts.seed --reset` empties every table and loads:

| Order | Customer (phone) | Situation |
| --- | --- | --- |
| ORD-10023 | Priya, 9876543210 | UPI, ₹4,348: shirts delivered yesterday, jeans in transit |
| ORD-10024 | Priya | COD kurta, confirmed, not packed yet |
| ORD-10025 | Rahul, 9123456780 | Delivered 10 days ago: return window closed |
| ORD-10026 | Ananya, 9988776655 | Delivered 2 days ago; the innerwear is not returnable |

Admin: `admin@demo.store`. The password is `DEMO_ADMIN_PASSWORD` from `backend/.env`, or a random one the seed prints. No password or key is ever written in the code: secrets come from `backend/.env`, which git ignores.

## Adding a migration

```bash
cd backend
# 1. Add or change SQLAlchemy models (each module's models.py; app/db/models.py imports them all)
# 2. Generate and review the migration, then apply it
uv run alembic revision --autogenerate -m "describe the change"
uv run alembic upgrade head
```

## What's next

Days 1–4 of the 6-day plan are in: the whole backend for Priya's week and the React screens for both sides — the customer app at http://localhost:5173 and the admin panel at http://localhost:5173/admin. Version 1.0.0 is the MVP demo build: the full returns flow on both phone and laptop, with all documents above. Next come the interactive presentation, rehearsal and a backup demo video; after the MVP, exchanges, customer cancellation and a hosted deployment (see the deployment strategy). See `docs/code-walkthrough.md` for how the code fits together, with Swagger walkthroughs.

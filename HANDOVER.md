# Handover: Threadline Order Tracking & Returns MVP

This is the starting point for the team taking over the project. Read this file first. It tells you what the system is, how to run it, where each document is, what is finished, and what is left.

| | |
| --- | --- |
| **Project** | Threadline: order tracking and returns for a single-brand online (D2C) store |
| **Handed over by** | Divyansh Agarwal |
| **Handed over to** | _name, team_ |
| **Handover date** | _date_ |
| **Version handed over** | `v1.0.0` (git tag on `main`) |
| **Status** | MVP complete, demoed on 11 Dec 2026, runs on a laptop (no hosted deployment yet) |
| **Support window** | _e.g. questions answered for 2 weeks after handover, by email or chat_ |

---

## 1. What the system does (in one minute)

A customer signs in with a **phone OTP** and sees each order split into **parcels (shipments)**, each with its own courier tracking timeline. A **simulated courier** sends **signed webhook events** (picked up, in transit, out for delivery, delivered, failed attempt, return to origin). Within **7 days of delivery** the customer can **return** an item. They see the **exact refund before confirming**, then choose **original payment** or **store credit** (cash-on-delivery orders get store credit only). The return pickup travels as a **reverse shipment**. The refund goes through a **fake payment gateway** with safe retries. Every status change sends a **notification** through an **outbox** and a background **worker**.

An **admin panel** creates test orders, packs parcels, simulates courier events, accepts or rejects returns, retries failed refunds and shows the message log.

**Not in v1.0.0:** exchanges, customer order cancellation, refunds for parcels returned to origin, a real SMS or email provider, a real courier or payment gateway, and hosted deployment.

---

## 2. Handover checklist

Tick each line together with the receiving team. The handover is complete when every line is ticked.

**Access**
- [ ] Added as collaborators on the GitHub repo (or repo ownership transferred)
- [ ] Can see the GitHub Actions CI runs and the GitGuardian check
- [ ] Have view or edit access to the project documents (section 4)

**Secrets** (shared in person or through a password manager, **never** by email, chat or in the repo)
- [ ] `JWT_SECRET`
- [ ] `COURIER_WEBHOOK_SECRET`
- [ ] `DEMO_ADMIN_PASSWORD`

**Running it**
- [ ] The receiving team set up the app **on their own machine using only this file and the README**
- [ ] Demo data loaded with the seed, customer and admin sign-in both work
- [ ] All tests pass on their machine (`uv run pytest`), frontend lint and build pass
- [ ] They ran the demo flow themselves: deliver, fail a delivery, return, refund

**Knowledge transfer**
- [ ] Walkthrough session held (architecture, code layout, the key decisions in section 6)
- [ ] Known issues and limitations (section 8) explained
- [ ] Remaining work (section 9) agreed and owner named

**Sign-off**
- Handed over by: ____________________ Date: __________
- Received by: ____________________ Date: __________

---

## 3. Access and secrets

| What | Where | Notes |
| --- | --- | --- |
| Source code | GitHub repo, branch `main`, tag `v1.0.0` | Every change goes through a pull request; CI must pass |
| CI | `.github/workflows/ci.yml` | Ruff, pytest, frontend lint and build; GitGuardian scans for leaked secrets |
| PR template | `.github/pull_request_template.md` | Includes "docs updated" and "safe release" checkboxes; please keep using them |
| Configuration | `backend/.env` (git-ignored), copied from `backend/.env.example` | The example lists every variable; it holds **no real secrets** |

**Secrets rule:** no password or key is ever written in the code. Secrets come only from `backend/.env`, which git ignores. If a secret is ever committed by mistake, treat it as leaked: change it, and remove it from the history. GitGuardian will flag it on the pull request.

| Secret | What breaks if it is missing |
| --- | --- |
| `JWT_SECRET` | Nothing breaks, but a random one is made at each start, so everyone is signed out on every restart |
| `COURIER_WEBHOOK_SECRET` | Same: a random one each start. The simulator and the API stay in step because both read it from the same `.env` |
| `DEMO_ADMIN_PASSWORD` | The seed makes a new random admin password each time and prints it |

Make a strong value with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## 4. Documents

| Document | Read it to learn | Where |
| --- | --- | --- |
| **This file** | How to take over the project | `HANDOVER.md` |
| README | Setup, tech stack, configuration, demo data | `README.md` |
| Code walkthrough | How the code fits together, day by day, with Swagger and click paths | `docs/code-walkthrough.md` |
| CHANGELOG | What changed in each version | `CHANGELOG.md` |
| PRD | Scope, user stories (CU, PU, CR, AD), business rules, refund formula, status flows, NFRs | Project docs (Claude) |
| HLD | Architecture, modules, database schema, API examples, key flows, security, decisions, risks | Project docs (Claude) |
| Test report | 95 tests by area, NFR compliance, hidden NFRs, performance and accessibility results, the 11 defects | Project docs (Claude) |
| Deployment & release strategy | Blue-green releases, expand-and-contract migrations, rollback plan, release checklist | Project docs (Claude) |
| Handover & runbook | How to operate the system day to day, common problems | Project docs (Claude) |
| Closure report | Goals against results, metrics, lessons learned | Project docs (Claude) |
| AI usage note | Which parts were AI-assisted and how they were checked | Project docs (Claude) |
| Backlog and 6-day plan | Every backlog item with its day and status (98 of 103 points done) | Project docs (Claude) |
| Demo deck and click-path script | The demo story, step by step, with fallbacks | Project docs (Claude) |

_Share the links to the "Project docs" with the receiving team and write them here:_

- PRD: _link_
- HLD: _link_
- Test report: _link_
- Deployment & release strategy: _link_
- Handover & runbook: _link_
- Closure report: _link_
- AI usage note: _link_
- Backlog: _link_
- Demo deck: _link_ · Click-path script: _link_ · Backup demo video: _link_

---

## 5. Run it from scratch

**Prerequisites:** Python 3.12+, [uv](https://docs.astral.sh/uv/), Node 22+, Docker Desktop (running), Git.

Use **4 terminals**. Run each block in its own terminal, from the repo folder.

```bash
# Terminal 1: database (once per session)
docker compose up -d db
```

```bash
# Terminal 2: backend API (http://localhost:8000)
cd backend
cp .env.example .env               # first time only, then fill in the secrets
uv sync                            # installs everything into .venv
uv run alembic upgrade head        # creates the tables
uv run python -m scripts.seed --reset
uv run fastapi dev app/main.py
```

```bash
# Terminal 3: notification worker
cd backend
uv run python -m app.notifications.worker
```

```bash
# Terminal 4: frontend (http://localhost:5173)
cd frontend
npm install                        # first time only
npm run dev
```

Then open two browser windows:

| Window | URL | Sign in with |
| --- | --- | --- |
| Customer | http://localhost:5173 | Priya `9876543210`, Rahul `9123456780` or Ananya `9988776655`. With `DEMO_MODE=true` the OTP is shown on screen |
| Admin (use an incognito window) | http://localhost:5173/admin/login | `admin@demo.store` and `DEMO_ADMIN_PASSWORD` (or the password the seed printed) |

Useful URLs: Swagger http://localhost:8000/docs · Health http://localhost:8000/api/v1/health (returns 503 if the database is down).

The green dot in the footer means the frontend can reach the backend.

### Demo data

`uv run python -m scripts.seed --reset` empties every table and loads:

| Order | Customer | Situation |
| --- | --- | --- |
| ORD-10023 | Priya | UPI, ₹4,348: shirts delivered yesterday, jeans in transit |
| ORD-10024 | Priya | COD kurta, confirmed, not packed yet |
| ORD-10025 | Rahul | Delivered 10 days ago: return window closed |
| ORD-10026 | Ananya | Delivered 2 days ago; the innerwear is not returnable |

To reset the data, run the seed again in a 5th terminal and refresh the browsers. **No need to stop the server.**

### Tests and lint

```bash
cd backend
uv run ruff check . && uv run ruff format --check .
uv run pytest                    # 95 tests; real-Postgres tests skip if Docker isn't running

cd ../frontend
npm run lint && npm run build
```

---

## 6. How it is built, and the decisions not to undo

**Tech stack:** FastAPI, SQLAlchemy 2, Alembic, Pydantic v2, PostgreSQL 16 on the backend; React 19, Vite, TypeScript, React Router, TanStack Query and Tailwind on the frontend; uv, Ruff, pytest and Testcontainers for tooling.

**Where things live:**

| Folder | What is in it |
| --- | --- |
| `backend/app/auth/` | Phone OTP login, customer and admin tokens |
| `backend/app/orders/` | Orders, order status rolled up from its parcels |
| `backend/app/shipping/` | Shipments, the signed courier webhook, the courier simulator |
| `backend/app/returns/` | Returns, eligibility rules (7-day window, non-returnable items) |
| `backend/app/refund/` | The refund calculator: pure functions, no database |
| `backend/app/payments/` | Refunds, the fake payment gateway, retries |
| `backend/app/notifications/` | Outbox, message templates, `worker.py` |
| `backend/app/audit/` | Status history |
| `status.py` in `orders/`, `shipping/`, `returns/`, `payments/` | The allowed status changes (state machines) |
| `backend/alembic/` | Database migrations |
| `backend/tests/` | The 95 pytest tests |
| `frontend/src/` | Customer app and admin panel |

**Design decisions.** Each one fixes a real problem. Please don't "simplify" them away; the HLD explains each in detail.

| Decision | Why |
| --- | --- |
| Money stored as whole **paise** (integers) | Decimal rupees in floats give rounding errors in refunds |
| Status changes only through the **state machines** in each `status.py` | Stops impossible jumps, such as "delivered" back to "in transit" |
| **Order status is calculated from its parcels** | One order can have one parcel delivered and another failed |
| Courier webhooks **signed with HMAC-SHA256** over `timestamp.body` and checked for age | Nobody can fake a "delivered" event; old events can't be replayed |
| Webhooks and refunds use **idempotency keys** (refund key `refund-return-<id>`) | A retried or duplicate request never refunds twice |
| **Row locks** and a version column on updates | Two admins, or the courier and an admin, can't overwrite each other |
| **Return pickups are shipments** with `purpose=RETURN_PICKUP` | Reuses the tracking timeline and courier webhook for free |
| Notifications go through a **transactional outbox** and a worker (`SKIP LOCKED`) | A message is sent only if the change was saved, and never lost if the sender is down |
| Secrets only from `.env` | Keeps keys out of git (see section 3) |

**Adding a database change:** edit the models, then

```bash
cd backend
uv run alembic revision --autogenerate -m "describe the change"   # review the generated file!
uv run alembic upgrade head
```

For a live system, follow **expand → migrate → contract** from the deployment strategy: add the new column first, move the data, and only remove the old column in a later release.

---

## 7. Common problems

| Problem | Fix |
| --- | --- |
| Footer dot is red / "can't reach backend" | Terminal 2 isn't running or crashed; check it. `http://localhost:8000/api/v1/health` should say ok |
| Health returns 503 | Postgres is down: start Docker Desktop, then `docker compose up -d db` |
| `alembic upgrade head` fails | Database not running, or `DATABASE_URL` in `.env` is wrong. Run it from inside `backend/` |
| Everyone is signed out after a restart | `JWT_SECRET` is empty in `.env`, so a new one was made. Set a fixed value |
| Admin password doesn't work | `DEMO_ADMIN_PASSWORD` is empty, so the seed made a random one. Use the one it printed, or set it in `.env` and run the seed again |
| A courier event sent from outside (e.g. Swagger or curl) is rejected with 401 `INVALID_SIGNATURE` | It must be signed with the same `COURIER_WEBHOOK_SECRET` as the API, and its timestamp must be recent. The admin's courier simulator signs events for you |
| No messages appear | The worker (terminal 3) isn't running |
| Seed reset seems stuck | Stop it (Ctrl+C), stop the worker, run the seed again, restart the worker |
| GitGuardian fails on a pull request | A secret was committed. Remove it, change the secret, push again |

The Handover & runbook document has more detail on each.

---

## 8. Known issues and limitations

- **Simulated outside services:** the courier, payment gateway and SMS are fakes. Connecting real ones means writing an adapter for each; the interfaces are in `shipping/`, `payments/` and `notifications/`.
- **`DEMO_MODE` must be `false` with real customers.** When it is `true`, the API returns the OTP and the login screen shows it.
- **Runs on a laptop only.** There is no hosted environment. The deployment strategy document describes the plan (blue-green with a health-checked switch).
- **Parcels returned to origin (RTO)** are tracked, but no refund is triggered for them yet.
- The test report lists all **11 defects** found during testing and how each was fixed.

---

## 9. Remaining work

From the backlog (98 of 103 points done) and the "Not in this version" list in `CHANGELOG.md`:

| Item | Notes |
| --- | --- |
| Exchanges | Was in early scope, deliberately dropped for the MVP |
| Customer order cancellation | Before packing |
| Refund for parcels returned to origin (RTO) | Reuse the refund flow |
| Real SMS, courier and payment adapters | See section 8 |
| Hosted deployment | Follow the deployment & release strategy |
| Remaining backlog items | See the backlog sheet for the open items and their points |

---

## 10. Contacts

| Role | Name | Contact |
| --- | --- | --- |
| Previous owner | Divyansh Agarwal | _email / chat_ |
| New owner | _name_ | _email / chat_ |
| Reviewer / manager | _name_ | _email / chat_ |

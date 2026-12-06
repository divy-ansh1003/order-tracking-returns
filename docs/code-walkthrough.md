# Code walkthrough

How the code fits together, added to each day. Read this before you present: it is what you will be asked about.

## Day 1: database, demo data, refund calculator

### The 18 tables (`app/*/models.py`)

Each module owns its tables, in its own `models.py`:

| Module | Tables |
| --- | --- |
| `customers` | `customer`, `store_credit_entry` |
| `auth` | `otp_challenge`, `admin_user` |
| `catalog` | `product`, `product_variant` |
| `orders` | `customer_order`, `order_item`, `payment` |
| `shipping` | `shipment`, `shipment_item`, `tracking_event` |
| `returns` | `return_request`, `return_item` |
| `payments` | `refund` |
| `notifications` | `notification` (the outbox) |
| `audit` | `status_history` |
| `core` | `idempotency_record` |

Things worth knowing:

- **Money is whole paise** (`BIGINT`): ₹4,348 is stored as `434800`. No floats, so no rounding errors.
- **Statuses are checked twice.** In code by the `status.py` state machines, and in the database by a `CHECK` constraint built from the same enum (`app/db/types.py`, `one_of`). If one is changed without the other, the tests fail.
- **`version` columns** on orders, shipments, returns and refunds give optimistic locking: SQLAlchemy adds `WHERE version = <old>` to every update, so two people changing the same row at once can't overwrite each other silently.
- **A return's pickup is a shipment** with `purpose = RETURN_PICKUP`, so tracking works the same for every parcel.
- **`tracking_event.courier_event_id` is unique.** A courier sending the same event twice can't create a second row. Day 2 builds on this.
- `app/db/models.py` imports every model so Alembic sees all 18 tables.

### The migration (`alembic/versions/0001_create_v2_tables.py`)

Generated from the models with `alembic revision --autogenerate`, then checked:
it upgrades, downgrades and upgrades again cleanly, and `alembic check` finds no difference between models and database.

### Demo data (`scripts/seed.py`)

`--reset` empties every table (`TRUNCATE ... RESTART IDENTITY`) and loads Priya's week. Dates are relative to now, so the demo looks the same whatever day you run it. Run it before every rehearsal.

### Refund calculator (`app/refund/calculator.py`)

Pure functions: no database, no clock, so it is easy to test.

- Each returned line: item amount, minus its share of the coupon, plus the tax paid on it, plus its share of shipping (seller-fault reasons only).
- The ₹50 return fee is taken once per return, and only for customer-fault reasons (`app/returns/reasons.py`).
- Shares are kept as exact fractions (`Fraction`) and rounded **half-up once, at the end**. Rounding each line first can be a paisa off; `test_rounding_happens_once_at_the_end` proves the difference.
- The refund is never negative.

### Tests added today

| File | What it proves |
| --- | --- |
| `tests/test_refund_calculator.py` | ₹1,012 (size issue) and ₹1,087 (damaged) from the PRD; fee once per return; returning everything for a seller fault refunds exactly ₹4,348; never negative; half-up rounding |
| `tests/test_database.py` | Migration creates 18 tables; health check sees the database; seed loads Priya's order; the database rejects an unknown status |

The database tests need Docker (Testcontainers), or a throwaway database in `TEST_DATABASE_URL`. Without either they are skipped.

## Day 2: sign-in, orders, shipments and the courier

### Sign-in (`app/auth/`)

- **OTP** (`service.py`): `request_otp` makes a random 6-digit code, stores only its **bcrypt hash**, and allows 3 requests per phone per 10 minutes. `verify_otp` locks the code after 5 wrong tries, creates the customer on first sign-in, and returns a token. With `DEMO_MODE=true` the code comes back in the response (`demo_code`), because no real SMS is sent.
- **Tokens** (`jwt.py`): HS256 JWTs with `sub` (the id) and `role` (`CUSTOMER` or `ADMIN`). Customer tokens last 24 h, admin 8 h.
- **Guards** (`deps.py`): `CustomerId` and `AdminId` are FastAPI dependencies. Put one in a route's parameters and the route needs that token; it receives the id.
- **Privacy rule:** customer routes look orders up by number and then check `customer_id`. Someone else's order answers **404, not 403**, so order numbers can't be probed.

### Orders (`app/orders/`)

- `service.create_order` is the one place an order is made (admin test orders and the seed both use it), so tax and totals are always calculated the same way.
- `rollup.py`: the order status is **worked out from its delivery shipments**, never set by hand. `rolled_up_status()` is a pure function: nothing picked up → `CONFIRMED`; some → `PARTIALLY_SHIPPED`; all → `SHIPPED`; some delivered → `PARTIALLY_DELIVERED`; all → `DELIVERED`.

### Shipments and the courier (`app/shipping/`)

```
real courier ──HTTP──▶ POST /webhooks/courier ─┐
                                               ├─▶ webhook.handle() ─▶ service.apply_event()
admin "Next event" ──▶ simulator.simulate() ───┘   (check signature)   (store, decide, apply)
```

- **Signature** (`webhook.py`): HMAC-SHA256 of `"<timestamp>.<raw body>"` with `COURIER_WEBHOOK_SECRET`, compared with `hmac.compare_digest` (constant time). Events older than 5 minutes are refused, so a captured request can't be replayed later.
- **The simulator signs its event and calls the same `handle()`**, so the demo uses the real code path, not a shortcut.
- **`apply_event`** locks the shipment row, then:
  1. Same `event_id` seen before → **duplicate**: reply 200, change nothing.
  2. Store the event (always — even ignored ones, with `applied = false`, so support can see what the courier sent).
  3. Apply only if it is a valid next step (`status.py`) **and** newer than the last applied event. A late "in transit" after "delivered" never moves the parcel backwards.
  4. Applying: new status, attempts +1 on a failed delivery, history row, order rollup, and **one notification row in the same transaction** (the outbox).
- After the last allowed failed attempt (`MAX_DELIVERY_ATTEMPTS`), the next step is return to origin (RTO), not another delivery.
- **Packing** (`pack_shipment`): an item quantity can be packed only once; the parcel gets a random `SX` tracking number and a promised date 3 days out.

### Review fixes from the Day 1 pull request

| Review point | Fix |
| --- | --- |
| 1. `--reset` could wipe a real database | `scripts/seed.py` refuses `--reset` unless the database host is local or `DEMO_MODE=true` |
| 2. Test leaked `DATABASE_URL` | Database fixtures moved to `tests/conftest.py`; they restore the environment afterwards |
| 3. Database limit of 3 attempts fought the setting | Migration `0002` changes the check to `attempts >= 0`; the service enforces `MAX_DELIVERY_ATTEMPTS` |

A bug found while testing by hand: the running app never imported all the models (only tests and the seed did), so the first request failed. `app/main.py` now imports `app.db.models`, and `tests/test_app_starts.py` checks it in a fresh Python process.

### Tests added today

| File | What it proves |
| --- | --- |
| `test_auth_and_orders.py` | OTP sign-in; wrong code ×5 locks; 4th request rate-limited; another customer's order is 404; tokens are role-checked; admin test order totals; admin filters |
| `test_courier.py` | Priya's jeans: failed once, then delivered → order `DELIVERED` and 4 messages; **duplicate event** changes nothing; **late event** stored but not applied; skipped step ignored; **forged signature** refused; 3 failures → RTO; packing once only; public tracking has no personal data; the rollup rule |
| `test_app_starts.py` | All models load when only the app is imported |

### Try it in Swagger (`http://localhost:8000/docs`)

1. `POST /auth/otp/request` with `{"phone": "9876543210"}` → copy `demo_code`.
2. `POST /auth/otp/verify` → copy `access_token` → **Authorize** button (top right) → paste.
3. `GET /me/orders/ORD-10023` → two parcels.
4. `POST /admin/auth/login` with the admin password the seed printed → Authorize with that token instead.
5. `POST /admin/shipments/SX100046/simulate` with `{}` → *Out for delivery*; again with `{"code": "DELIVERY_FAILED"}`; then `{}` twice → *Delivered*.
6. `GET /admin/orders/ORD-10023` → the order is now `DELIVERED`.

## Day 3: returns, refunds and messages

### The journey in code

```
POST /me/orders/{n}/returns ─▶ returns.service.create_return ─▶ RMA-1001 APPROVED + pickup parcel (RETURN_PICKUP)
courier: pickup PICKED_UP    ─▶ shipping.move_shipment ─▶ returns.on_pickup_event ─▶ return PICKED_UP
courier: pickup DELIVERED    ─▶ returns.receive ─▶ payments.start_refund ─▶ REFUND_INITIATED
   after commit              ─▶ payments.process_refund ─▶ fake gateway ─▶ SUCCESS ─▶ return REFUNDED
every step                   ─▶ one notification row ─▶ worker sends it ─▶ Priya's Messages
```

### Eligibility (`app/returns/eligibility.py`)

Per item, not per order: its parcel was delivered; today is within the product's window (7 days) of **that parcel's** delivery, until 23:59 IST; the product is returnable; the quantity isn't already in an active return. A rejected or cancelled return frees its quantity again. Each "no" comes with a reason the customer sees ("Not delivered yet", "Return window closed on 2 Dec", "This item can't be returned").

### Creating a return (`app/returns/service.py`, `create_return`)

One database transaction, in this order:

1. **Lock the order row** (`SELECT … FOR UPDATE`). Two requests for the same order now wait in line, so they can't both take the same shirts.
2. **Idempotency key** (`app/core/idempotency.py`): if this customer already sent this key, return the saved answer (a double click gets the same RMA). Same key with a different body → 409 `IDEMPOTENCY_CONFLICT`.
3. Check eligibility and the refund method (COD → store credit only), then calculate the refund.
4. Save the return as `REQUESTED`, move it to `APPROVED` (eligible returns are approved automatically), book the pickup parcel, queue the "approved" message, save the answer under the key.
5. **Commit once.** If anything fails before this, *nothing* is saved: no return, no pickup, no message, no saved answer, so retrying just works.

### Refunds (`app/payments/`)

- **Store credit:** paid in the same transaction as receiving the return (a `store_credit_entry` row); balance = sum of entries.
- **Original payment:** the refund row is created as `INITIATED` with `idempotency_key = refund-return-<id>`, then sent to the gateway **after** the commit. On failure it stays `INITIATED`; the worker retries; after `REFUND_MAX_RETRIES` (3) it becomes `FAILED` and shows in the admin's failed-refunds list, whose **Retry** button tries again with the **same key**.
- `gateway.py` is a pretend gateway that behaves like a real one: the same key never pays twice. Set `GATEWAY_FAILURE_RATE=0.5` in `backend/.env` to watch retries happen.

### The worker (`app/notifications/worker.py`)

Every 2 seconds: takes `PENDING` notifications with `FOR UPDATE SKIP LOCKED` (two workers never send the same message), "sends" each by logging the SMS text, marks it `SENT`; then retries unconfirmed refunds. A crash in one loop is logged and the next loop carries on.

### Two bugs the tests caught today

| Bug | Fix |
| --- | --- |
| After cancelling, the answer still showed the deleted pickup parcel | Reload the return after the commit (`db.refresh`) |
| Rejecting a parcel that was only *picked up* broke the state machine (it must arrive before it's inspected) | Reject moves it to `RECEIVED` first, then `REJECTED` |

### Tests added today (`tests/test_returns.py`, `tests/test_worker.py`)

| Test | Proves |
| --- | --- |
| `test_priyas_return…1012_back_on_upi` | The whole journey: quote ₹1,012 → RMA-1001 → pickup → warehouse → refund `SUCCESS`, 1 gateway call, 4 messages in order |
| `test_double_submit_with_the_same_key…` | **Failure point 1:** a double click creates one return |
| `test_two_returns_at_the_same_moment…` | Two parallel requests for the same shirts: one 201, one 409 |
| `test_a_crash_halfway_saves_nothing` | **Failure point 2:** pickup booking crashes → 500, and no return, message or saved answer exists; the retry succeeds |
| `test_quote_matches_the_prd_worked_example` | **Failure point 3:** ₹1,012 and ₹1,087 through the API |
| `test_a_failing_gateway…never_pays_twice` | Gateway down → 3 tries → `FAILED` → admin retry → paid exactly once |
| Others | Window closed / not returnable / not delivered reasons; COD → store credit only; store credit paid at once; cancel before pickup frees the item; cancel after pickup refused; admin reject; another customer's return is 404; the worker sends each message once |

### Try it in Swagger (after Day 2's steps)

1. As Priya: `GET /me/orders/ORD-10023/return-options` → the shirt shows `returnable_quantity: 2`.
2. `POST /me/orders/ORD-10023/returns/quote` with `{"reason": "SIZE_ISSUE", "items": [{"order_item_id": 1, "quantity": 1}]}` → `total_paise: 101200`.
3. `POST /me/orders/ORD-10023/returns` with the same items plus `"refund_method": "ORIGINAL"`, and any text in the `idempotency-key` box → `RMA-1001`, `APPROVED`, and a `pickup.awb` → copy it.
4. As admin: `POST /admin/shipments/<pickup awb>/simulate` with `{}` four times.
5. As Priya: `GET /me/returns/RMA-1001` → `REFUNDED`, with the full timeline.
6. Start the worker in a second terminal (`uv run python -m app.notifications.worker`), then `GET /me/notifications` → every message, newest first.

## Day 4: the screens (customer app and admin panel)

The React app in `frontend/src` talks only to the API we built on Days 1–3. No business rule lives in the browser: refund amounts, return windows and allowed status changes all come from the backend.

### How the frontend is organised

| Folder / file | What it does |
| --- | --- |
| `api/types.ts` | TypeScript shapes of every API answer (money is always integer paise) |
| `api/endpoints.ts` | One small function per endpoint, e.g. `createReturn(token, order, body, idempotencyKey)` |
| `auth/AuthContext.tsx` | Who is signed in. Customer token in `localStorage` (stays signed in); admin token in `sessionStorage` (forgotten when the tab closes) |
| `auth/Guards.tsx` | `RequireCustomer` / `RequireAdmin`: signed-out visitors go to the right sign-in page |
| `auth/useApi.ts` | On a 401/403 answer, signs the user out so they can sign in again |
| `components/ui.tsx` | Buttons, cards, `StatusBadge` (colour **and** words), `Loading`, `ErrorNote` (shows the backend's own message) |
| `components/TrackingTimeline.tsx`, `ShipmentCard.tsx` | One parcel: contents, AWB, failed-attempt banner, timeline. Used by both sides |
| `components/CourierButtons.tsx` | Admin only: plays the courier through the real signed webhook |
| `components/CustomerLayout.tsx` | Phone-sized layout: header, bottom tabs (Orders, Messages, Account) |
| `components/AdminLayout.tsx` | Wide layout with a sidebar |
| `lib/format.ts` | `formatRupees(101200)` → `₹1,012`, dates, `humanize('OUT_FOR_DELIVERY')` → `Out for delivery` |
| `router.tsx` | Every URL and which page it shows |

Data fetching uses TanStack Query. Customer pages refetch every 4–5 seconds, which is how a courier event clicked in the admin window shows up on Priya's phone without a reload.

### Screens

| URL | Screen | PRD story |
| --- | --- | --- |
| `/login` | Phone → 6-digit code (demo mode shows the code, with a **Fill in** button) | CU-1 |
| `/orders` | Order cards with status badges | CU-2 |
| `/orders/:n` | One card per parcel with its timeline, **Return items** with the last day, returns, payment summary | CU-3 |
| `/orders/:n/return` | 3 steps: items → reason → review (refund method + the live refund breakdown) → **Confirm return** | CU-5, CU-7 |
| `/returns/:rma` | Progress steps, pickup tracking, full history, **Cancel this return** before pickup | CU-8 |
| `/messages`, `/account` | Every SMS we sent; store credit balance and sign out | CU-9, CU-7 |
| `/track/:awb` | Public tracking without signing in (no name, phone or address) | PU-1 |
| `/admin/orders` | Filter + search, **+ Create test order** (stands in for checkout) | AD-1 |
| `/admin/orders/:n` | Items with **Pack into a new parcel**; each parcel with the courier simulator (**Next event**, **Delivery failed**, **Send back to warehouse (RTO)**) | AD-2, AD-3 |
| `/admin/returns`, `/admin/returns/:rma` | Returns list; pickup simulator; **Accept and refund** / **Reject…** while the parcel is picked up | AD-3, AD-4, AD-6 |
| `/admin/refunds` | Failed refunds with **Retry** (same idempotency key, so never paid twice) | AD-5 |
| `/admin/messages` | The outbox: `PENDING` until the worker sends it | AD-6 |

### Design choices worth saying out loud

- **The double-click guard starts in the browser.** The return form creates one `crypto.randomUUID()` when it opens and sends it as `Idempotency-Key` on every submit. A double click or a retry after a timeout hits the same key, so the backend returns the same RMA instead of making two.
- **The refund number is the backend's.** The review step calls `/returns/quote`; the screen only formats what comes back. The browser can't show ₹1,012 while the server pays ₹1,087.
- **Errors say what happened.** `ErrorNote` shows the backend's message ("Return window closed on 2 Dec") instead of "Something went wrong".
- **Accessible by default.** Badges always have words, not just colour; every input has a label; focus shows an orange ring; buttons are at least 44 px tall.
- **One app for phone and laptop.** The customer app is responsive (Tailwind `md:`/`lg:` breakpoints). On a phone: one column and bottom tabs. On a laptop (768 px and wider): the tabs move into the header and pages use two columns — on the order page, parcels sit on the left with the return button and payment on the right; in the return review, the refund breakdown stays beside the choices. The admin panel works on both too (sidebar on a laptop, menu on top on a phone).
- **Manual accept/reject is only offered while the return is `PICKED_UP`.** Once the courier marks the pickup delivered, the backend accepts it on its own (Day 3), so the button would have nothing to do.

### Bug found while building

| Bug | Fix |
| --- | --- |
| The admin "Warehouse check" appeared after the pickup was delivered, when the backend had already accepted the return and the button could only fail | Show it only while the return is `PICKED_UP` |

### Checked

- `npm run lint` (oxlint) clean; `npm run build` (TypeScript + Vite) passes.
- The same click-through passes at phone width (390 px) and laptop width (1440 px).
- Clicked through the whole of Priya's week in a real browser against the seeded backend, with no console errors: sign in → orders → parcel tracking → return (₹1,012) → admin marks the jeans **Delivery failed** → Priya sees the orange banner → admin packs the COD kurta → pickup → accept → refund `SUCCESS` → every SMS on Priya's Messages tab.

### Try it (click path)

Before each run: `uv run python -m scripts.seed --reset` in `backend`, and keep the API, the worker and `npm run dev` running.

1. **Customer window** http://localhost:5173 → phone `9876543210` → **Send code** → **Fill in** → **Verify and sign in**.
2. Open **ORD-10023**: parcel 1 delivered, parcel 2 in transit.
3. **Admin window** (incognito) http://localhost:5173/admin/login → sign in → **ORD-10023** → on Parcel 2 click **Next event: Out for delivery**, then **Delivery failed**.
4. Back in the customer window (no reload): Parcel 2 turns orange with "Customer not available. Attempt 1 of 3".
5. Customer: **Return items** → shirt quantity 1 → **Continue** → *Size or fit issue* → **Continue** → see the breakdown (₹1,000 − ₹100 + ₹162 − ₹50 = **₹1,012**) → **Confirm return · ₹1,012**.
6. Admin: **Returns** → **RMA-1001** → click **Next event** until the pickup is delivered (or after the first click, **Accept and refund ₹1,012**).
7. Customer: the return shows **Refunded**; **Messages** shows each SMS.
8. Admin: **ORD-10024** → pick 1 in *Pack now* → **Pack into a new parcel** → a new AWB appears.

## Day 5: Week 4 checks (testing, NFRs, release readiness)

The app was checked against the PRD and its non-functional requirements, then made ready to release safely. Four real problems were found and fixed; the suite is now 95 tests.

| Check | What was found | Fix | Where |
| --- | --- | --- | --- |
| Performance: 498 orders for one customer, 200 timed requests per endpoint | `GET /me/orders` ran one query per order (N+1): 238 ms median | Load every order's items in one query with `selectinload` | `app/orders/service.py`; `test_customer_order_list_loads_items_in_one_query` counts the queries |
| Spec check against the PRD | AD-1 says admins search by order number **or phone**; only order numbers worked | Search also matches the phone's digits ("98765 43210", "+91 …") | `admin_list` in `app/orders/service.py`; `test_admin_search_finds_orders_by_phone_or_order_number` |
| Outage: Postgres stopped under the running API | `/health` said "database down" but returned HTTP 200 | Returns 503, so a load balancer or a blue-green switch stops sending traffic | `app/api/v1/ping.py`; `test_health_is_503_when_the_database_is_down` |
| Accessibility: axe-core WCAG 2 AA on 12 screens | Two low-contrast labels in the admin panel | Darker text colours | `AdminLoginPage.tsx`, `BackendStatus.tsx` (now takes a colour) |

**Why the N+1 test adds five orders first:** with Priya's two seeded orders, one query per order is only three queries, so the test would pass even without the fix. With seven orders the old code runs eight queries and the test fails, which proves it guards the fix.

**Docs kept up to date:** `.github/pull_request_template.md` asks every pull request to tick tests, docs and "safe to release" (expand-only migrations, no secrets). `CHANGELOG.md` records each version; this build is `v1.0.0`.

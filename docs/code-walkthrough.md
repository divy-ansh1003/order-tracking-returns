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

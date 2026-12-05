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

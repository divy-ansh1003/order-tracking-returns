"""Database tests: migrations, seed and constraints (fixtures in conftest.py)."""

import pytest
from sqlalchemy import select, text

pytestmark = pytest.mark.integration


def test_all_18_tables_exist(migrated_session):
    with migrated_session() as db:
        count = db.scalar(
            text(
                "SELECT count(*) FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_name <> 'alembic_version'"
            )
        )
    assert count == 18


def test_health_reports_database_up(api):
    assert api.get("/api/v1/health").json() == {"status": "ok", "database": "up"}


def test_seed_loads_priyas_order(seeded):
    from app.orders.models import CustomerOrder

    with seeded() as db:
        order = db.scalar(select(CustomerOrder).where(CustomerOrder.order_number == "ORD-10023"))

        assert order.total_paise == 434_800  # Rs 4,348, the PRD worked example
        assert order.status == "PARTIALLY_DELIVERED"
        assert [s.status for s in order.shipments] == ["DELIVERED", "IN_TRANSIT"]


def test_database_rejects_an_unknown_status(seeded):
    from sqlalchemy.exc import IntegrityError

    with seeded() as db, pytest.raises(IntegrityError):
        db.execute(text("UPDATE customer_order SET status = 'LOST' WHERE id = 1"))
        db.flush()


def test_reset_is_refused_for_a_remote_database(monkeypatch):
    from app.core.config import get_settings
    from scripts.seed import safe_to_reset

    monkeypatch.setattr(get_settings(), "demo_mode", False)
    assert safe_to_reset("postgresql+psycopg://u:p@localhost:5432/x")
    assert not safe_to_reset("postgresql+psycopg://u:p@db.example.com:5432/prod")

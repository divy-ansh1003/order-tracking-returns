"""Integration tests against a real Postgres.

Uses Testcontainers (Docker) by default. To use a Postgres you already run instead, set
TEST_DATABASE_URL (it must be an empty, throwaway database). Skipped when neither is available.
Run only these with: pytest -m integration
"""

import os

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def postgres_url():
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        yield url
        return
    try:
        from testcontainers.community.postgres import PostgresContainer

        container = PostgresContainer("postgres:16-alpine", driver="psycopg")
        container.start()
    except Exception as exc:  # Docker not running / not installed
        pytest.skip(f"Docker not available: {exc}")
    yield container.get_connection_url()
    container.stop()


@pytest.fixture(scope="module")
def migrated_session(postgres_url):
    """Runs every migration, then hands out a session factory for that database."""
    os.environ["DATABASE_URL"] = postgres_url
    from alembic import command
    from alembic.config import Config

    from app.core.config import get_settings

    get_settings.cache_clear()
    config = Config("alembic.ini")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    engine = create_engine(postgres_url)
    yield sessionmaker(bind=engine)
    engine.dispose()
    get_settings.cache_clear()


def test_all_18_tables_exist(migrated_session):
    with migrated_session() as db:
        count = db.scalar(
            text(
                "SELECT count(*) FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_name <> 'alembic_version'"
            )
        )
    assert count == 18


def test_health_reports_database_up(migrated_session, monkeypatch):
    from fastapi.testclient import TestClient

    from app.db import session as db_session
    from app.main import create_app

    monkeypatch.setattr(db_session, "SessionLocal", migrated_session)
    response = TestClient(create_app()).get("/api/v1/health")
    assert response.json() == {"status": "ok", "database": "up"}


def test_seed_loads_priyas_order(migrated_session):
    from app.orders.models import CustomerOrder
    from scripts.seed import reset, seed

    with migrated_session() as db:
        reset(db)
        seed(db, password="test-only")
        db.commit()
        order = db.scalar(select(CustomerOrder).where(CustomerOrder.order_number == "ORD-10023"))

        assert order.total_paise == 434_800  # Rs 4,348, the PRD worked example
        assert order.status == "PARTIALLY_DELIVERED"
        assert [s.status for s in order.shipments] == ["DELIVERED", "IN_TRANSIT"]


def test_database_rejects_an_unknown_status(migrated_session):
    from sqlalchemy.exc import IntegrityError

    with migrated_session() as db, pytest.raises(IntegrityError):
        db.execute(text("UPDATE customer_order SET status = 'LOST' WHERE id = 1"))
        db.flush()

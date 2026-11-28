"""Integration test: real Postgres in Docker via Testcontainers.

Skipped automatically when Docker isn't available. Run only these with: pytest -m integration
"""

import pytest

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def postgres_url():
    try:
        from testcontainers.community.postgres import PostgresContainer

        container = PostgresContainer("postgres:16-alpine", driver="psycopg")
        container.start()
    except Exception as exc:  # Docker not running / not installed
        pytest.skip(f"Docker not available: {exc}")
    yield container.get_connection_url()
    container.stop()


def test_migrations_run_and_health_reports_database_up(postgres_url, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", postgres_url)

    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.core.config import get_settings
    from app.db import session as db_session

    get_settings.cache_clear()
    command.upgrade(Config("alembic.ini"), "head")

    engine = create_engine(postgres_url)
    monkeypatch.setattr(db_session, "SessionLocal", sessionmaker(bind=engine))

    from fastapi.testclient import TestClient

    from app.main import create_app

    response = TestClient(create_app()).get("/api/v1/health")
    assert response.json() == {"status": "ok", "database": "up"}

    get_settings.cache_clear()

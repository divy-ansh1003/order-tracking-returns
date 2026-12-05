import os
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.clock import get_now
from app.main import create_app

FIXED_NOW = datetime(2026, 11, 30, 4, 30, tzinfo=UTC)

# Settings the database tests run with. Set before the app reads its settings, put back after.
TEST_ENV = {
    "DEMO_MODE": "true",
    "JWT_SECRET": "test-only-jwt-secret-not-used-anywhere-real",
    "COURIER_WEBHOOK_SECRET": "test-only-courier-secret",
}


@pytest.fixture
def app():
    app = create_app()
    app.dependency_overrides[get_now] = lambda: lambda: FIXED_NOW
    return app


@pytest.fixture
def client(app):
    # raise_server_exceptions=False lets us check the 500 error format too
    return TestClient(app, raise_server_exceptions=False)


# ---- real Postgres -------------------------------------------------------------------
# Uses Testcontainers (Docker) by default. To use a Postgres you already run instead, set
# TEST_DATABASE_URL to an empty, throwaway database. Skipped when neither is available.


@pytest.fixture(scope="session")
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


@pytest.fixture(scope="session")
def migrated_session(postgres_url):
    """Runs every migration, then hands out a session factory for that database."""
    from alembic import command
    from alembic.config import Config

    from app.core.config import get_settings

    saved = {key: os.environ.get(key) for key in [*TEST_ENV, "DATABASE_URL"]}
    os.environ.update(TEST_ENV, DATABASE_URL=postgres_url)
    get_settings.cache_clear()

    config = Config("alembic.ini")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    engine = create_engine(postgres_url)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    engine.dispose()

    for key, value in saved.items():  # leave the environment as we found it
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    get_settings.cache_clear()


@pytest.fixture
def seeded(migrated_session):
    """A fresh copy of the demo data (Priya's week) for each test."""
    from scripts.seed import reset, seed

    with migrated_session() as db:
        reset(db)
        seed(db, password="test-admin-password")
        db.commit()
    return migrated_session


@pytest.fixture
def api(seeded):
    """TestClient on the real database, with the real clock."""
    from app.db.session import get_db

    def test_db():
        db = seeded()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = test_db
    return TestClient(app, raise_server_exceptions=False)

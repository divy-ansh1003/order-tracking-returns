from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.core.clock import get_now
from app.main import create_app

FIXED_NOW = datetime(2026, 11, 30, 4, 30, tzinfo=UTC)


@pytest.fixture
def app():
    app = create_app()
    app.dependency_overrides[get_now] = lambda: lambda: FIXED_NOW
    return app


@pytest.fixture
def client(app):
    # raise_server_exceptions=False lets us check the 500 error format too
    return TestClient(app, raise_server_exceptions=False)

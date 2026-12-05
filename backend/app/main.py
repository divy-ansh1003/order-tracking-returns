"""FastAPI entry point.

Run with: uv run fastapi dev app/main.py   (or: uvicorn app.main:app --reload)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import ping
from app.auth import router as auth
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.db import models as _all_models  # noqa: F401  (loads all 18 models up front)
from app.notifications import router as notifications
from app.orders import router as orders
from app.payments import router as payments
from app.returns import router as returns
from app.shipping import router as shipping

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/docs",  # Swagger UI
        redoc_url="/redoc",
    )

    # Only the frontend origin may call the API from a browser.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
    )

    register_error_handlers(app)

    app.include_router(ping.router, prefix=API_PREFIX)
    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(orders.router, prefix=API_PREFIX)
    app.include_router(shipping.router, prefix=API_PREFIX)
    app.include_router(returns.router, prefix=API_PREFIX)
    app.include_router(payments.router, prefix=API_PREFIX)
    app.include_router(notifications.router, prefix=API_PREFIX)

    return app


app = create_app()

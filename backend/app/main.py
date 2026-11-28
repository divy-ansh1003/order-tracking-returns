"""FastAPI entry point.

Run with: uv run fastapi dev app/main.py   (or: uvicorn app.main:app --reload)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import ping
from app.core.config import get_settings
from app.core.errors import register_error_handlers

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
        allow_headers=["Authorization", "Content-Type"],
    )

    register_error_handlers(app)

    app.include_router(ping.router, prefix=API_PREFIX)
    # Routers added as the backlog reaches them:
    #   auth (B-07, B-17), orders (B-09, B-18, B-19), returns (B-12..B-14, B-20), audit (B-22)

    return app


app = create_app()

"""Simple endpoints the frontend and hosting platform use to check the backend."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.clock import Now, get_now
from app.db.session import get_db

router = APIRouter(tags=["health"])


class PingResponse(BaseModel):
    status: str
    time: datetime


class HealthResponse(BaseModel):
    status: str
    database: str


@router.get("/ping", response_model=PingResponse)
def ping(now: Annotated[Now, Depends(get_now)]) -> PingResponse:
    return PingResponse(status="ok", time=now())


@router.get("/health", response_model=HealthResponse)
def health(db: Annotated[Session, Depends(get_db)], response: Response) -> HealthResponse:
    """Readiness check. 503 when the database is down, so a load balancer or a rolling
    deploy stops sending traffic to this instance until it recovers."""
    try:
        db.execute(text("SELECT 1"))
        return HealthResponse(status="ok", database="up")
    except Exception:
        response.status_code = 503
        return HealthResponse(status="degraded", database="down")

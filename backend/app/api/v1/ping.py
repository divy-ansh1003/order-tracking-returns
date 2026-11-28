"""Simple endpoints the frontend and hosting platform use to check the backend."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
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
def health(db: Annotated[Session, Depends(get_db)]) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
        return HealthResponse(status="ok", database="up")
    except Exception:
        return HealthResponse(status="degraded", database="down")

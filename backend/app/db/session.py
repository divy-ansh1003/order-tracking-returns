"""Database engine and the per-request session dependency."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """All SQLAlchemy models inherit from this. app/db/models.py imports every model."""


engine = create_engine(get_settings().database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, closed afterwards.

    Services decide when to commit, so a status change and its history row
    are saved in the same transaction.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

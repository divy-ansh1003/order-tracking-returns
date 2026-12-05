"""Small helpers shared by all models."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

# Every time is stored with its time zone (TIMESTAMPTZ), in UTC.
TZDateTime = DateTime(timezone=True)


def one_of(column: str, enum: type[StrEnum], name: str) -> CheckConstraint:
    """CHECK (column IN (...)) built from a StrEnum, so code and database agree."""
    values = ", ".join(f"'{member.value}'" for member in enum)
    return CheckConstraint(f"{column} IN ({values})", name=name)


def created_at_column() -> Mapped[datetime]:
    return mapped_column(TZDateTime, server_default=func.now(), nullable=False)

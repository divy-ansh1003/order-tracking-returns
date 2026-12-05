from datetime import datetime
from enum import StrEnum

from sqlalchemy import BigInteger, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.db.types import created_at_column, one_of


class EntityType(StrEnum):
    ORDER = "ORDER"
    SHIPMENT = "SHIPMENT"
    RETURN = "RETURN"
    REFUND = "REFUND"


class ActorType(StrEnum):
    ADMIN = "ADMIN"
    CUSTOMER = "CUSTOMER"
    COURIER = "COURIER"
    SYSTEM = "SYSTEM"


class StatusHistory(Base):
    """Append-only audit trail. No foreign key: it points at four different tables."""

    __tablename__ = "status_history"
    __table_args__ = (
        one_of("entity_type", EntityType, "ck_history_entity_type"),
        one_of("actor_type", ActorType, "ck_history_actor_type"),
        Index("ix_history_entity", "entity_type", "entity_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(10))
    entity_id: Mapped[int] = mapped_column(BigInteger)
    from_status: Mapped[str | None] = mapped_column(String(20))  # NULL for the first entry
    to_status: Mapped[str] = mapped_column(String(20))
    actor_type: Mapped[str] = mapped_column(String(10))
    actor_id: Mapped[int | None] = mapped_column(BigInteger)
    note: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = created_at_column()

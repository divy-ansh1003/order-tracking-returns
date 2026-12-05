from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import BigInteger, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.db.types import TZDateTime, created_at_column, one_of


class Channel(StrEnum):
    SMS = "SMS"
    EMAIL = "EMAIL"


class NotificationStatus(StrEnum):
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"


class Notification(Base):
    """The outbox: written in the same transaction as the change it describes."""

    __tablename__ = "notification"
    __table_args__ = (
        one_of("channel", Channel, "ck_notification_channel"),
        one_of("status", NotificationStatus, "ck_notification_status"),
        Index("ix_outbox", "status", "created_at"),
        Index("ix_inbox", "customer_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customer.id"))
    channel: Mapped[str] = mapped_column(String(10), default=Channel.SMS)
    template: Mapped[str] = mapped_column(String(40))  # ORDER_SHIPPED, REFUND_ISSUED ...
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(
        String(10), default=NotificationStatus.PENDING, server_default="PENDING"
    )
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = created_at_column()
    sent_at: Mapped[datetime | None] = mapped_column(TZDateTime)

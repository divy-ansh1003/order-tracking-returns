from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.db.types import TZDateTime, created_at_column, one_of
from app.shipping.status import ShipmentPurpose, ShipmentStatus

if TYPE_CHECKING:
    from app.orders.models import CustomerOrder, OrderItem
    from app.returns.models import ReturnRequest


class Shipment(Base):
    """A parcel. purpose ORDER = delivery; RETURN_PICKUP and REPLACEMENT belong to a return."""

    __tablename__ = "shipment"
    __table_args__ = (
        one_of("purpose", ShipmentPurpose, "ck_shipment_purpose"),
        one_of("status", ShipmentStatus, "ck_shipment_status"),
        CheckConstraint("attempts >= 0", name="ck_shipment_attempts"),  # limit is a setting
        CheckConstraint("(purpose = 'ORDER') = (return_id IS NULL)", name="ck_shipment_return"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    awb: Mapped[str] = mapped_column(String(20), unique=True)  # tracking number
    order_id: Mapped[int] = mapped_column(ForeignKey("customer_order.id"), index=True)
    return_id: Mapped[int | None] = mapped_column(ForeignKey("return_request.id"), index=True)
    purpose: Mapped[str] = mapped_column(String(15))
    courier: Mapped[str] = mapped_column(
        String(40), default="SimExpress", server_default="SimExpress"
    )
    status: Mapped[str] = mapped_column(String(20), default=ShipmentStatus.CREATED)
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    promised_date: Mapped[date | None] = mapped_column(Date)
    delivered_at: Mapped[datetime | None] = mapped_column(TZDateTime)
    last_event_at: Mapped[datetime | None] = mapped_column(TZDateTime)
    created_at: Mapped[datetime] = created_at_column()
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")

    __mapper_args__ = {"version_id_col": version}

    order: Mapped["CustomerOrder"] = relationship(back_populates="shipments")
    return_request: Mapped["ReturnRequest | None"] = relationship(back_populates="shipments")
    items: Mapped[list["ShipmentItem"]] = relationship(
        back_populates="shipment", cascade="all, delete-orphan"
    )
    events: Mapped[list["TrackingEvent"]] = relationship(
        back_populates="shipment", order_by="TrackingEvent.occurred_at"
    )


class ShipmentItem(Base):
    __tablename__ = "shipment_item"
    __table_args__ = (CheckConstraint("quantity > 0", name="ck_shipment_item_quantity"),)

    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("shipment.id", ondelete="CASCADE"), primary_key=True
    )
    order_item_id: Mapped[int] = mapped_column(ForeignKey("order_item.id"), primary_key=True)
    quantity: Mapped[int] = mapped_column(Integer)

    shipment: Mapped[Shipment] = relationship(back_populates="items")
    order_item: Mapped["OrderItem"] = relationship()


class TrackingEvent(Base):
    """Every courier event is kept, even ones ignored as late or invalid (applied = false)."""

    __tablename__ = "tracking_event"
    __table_args__ = (Index("ix_event_shipment", "shipment_id", "occurred_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    shipment_id: Mapped[int] = mapped_column(ForeignKey("shipment.id"))
    courier_event_id: Mapped[str] = mapped_column(String(64), unique=True)  # makes repeats harmless
    code: Mapped[str] = mapped_column(String(30))
    city: Mapped[str | None] = mapped_column(String(80))
    note: Mapped[str | None] = mapped_column(String(200))
    occurred_at: Mapped[datetime] = mapped_column(TZDateTime)
    received_at: Mapped[datetime] = created_at_column()
    applied: Mapped[bool] = mapped_column(Boolean)
    raw: Mapped[dict[str, Any]] = mapped_column(JSONB)

    shipment: Mapped[Shipment] = relationship(back_populates="events")

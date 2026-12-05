from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.db.types import created_at_column, one_of
from app.payments.status import RefundMethod
from app.returns.reasons import ReasonCategory
from app.returns.status import ReturnStatus, ReturnType

if TYPE_CHECKING:
    from app.orders.models import CustomerOrder, OrderItem
    from app.shipping.models import Shipment


class ReturnRequest(Base):
    __tablename__ = "return_request"
    __table_args__ = (
        one_of("type", ReturnType, "ck_return_type"),
        one_of("status", ReturnStatus, "ck_return_status"),
        one_of("reason_category", ReasonCategory, "ck_return_reason_category"),
        one_of("refund_method", RefundMethod, "ck_return_refund_method"),
        CheckConstraint("estimated_refund_paise >= 0", name="ck_return_estimate"),
        Index("ix_return_queue", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    rma_number: Mapped[str] = mapped_column(String(20), unique=True)  # RMA-1042
    order_id: Mapped[int] = mapped_column(ForeignKey("customer_order.id"), index=True)
    type: Mapped[str] = mapped_column(String(10), default=ReturnType.RETURN)
    status: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(String(40))
    reason_category: Mapped[str] = mapped_column(String(10))
    comment: Mapped[str | None] = mapped_column(String(300))
    refund_method: Mapped[str | None] = mapped_column(String(15))  # NULL for exchanges
    estimated_refund_paise: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    rejection_reason: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = created_at_column()
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")

    __mapper_args__ = {"version_id_col": version}

    order: Mapped["CustomerOrder"] = relationship(back_populates="returns")
    items: Mapped[list["ReturnItem"]] = relationship(
        back_populates="return_request", order_by="ReturnItem.id", cascade="all, delete-orphan"
    )
    shipments: Mapped[list["Shipment"]] = relationship(
        back_populates="return_request", order_by="Shipment.id"
    )


class ReturnItem(Base):
    __tablename__ = "return_item"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_return_item_quantity"),
        CheckConstraint("refund_paise >= 0", name="ck_return_item_refund"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    return_id: Mapped[int] = mapped_column(
        ForeignKey("return_request.id", ondelete="CASCADE"), index=True
    )
    order_item_id: Mapped[int] = mapped_column(ForeignKey("order_item.id"), index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    exchange_variant_id: Mapped[int | None] = mapped_column(ForeignKey("product_variant.id"))
    refund_paise: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")

    return_request: Mapped[ReturnRequest] = relationship(back_populates="items")
    order_item: Mapped["OrderItem"] = relationship()

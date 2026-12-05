from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.db.types import TZDateTime, created_at_column, one_of
from app.orders.status import OrderStatus

if TYPE_CHECKING:
    from app.catalog.models import ProductVariant
    from app.customers.models import Customer
    from app.returns.models import ReturnRequest
    from app.shipping.models import Shipment


class PaymentMethod(StrEnum):
    CARD = "CARD"
    UPI = "UPI"
    COD = "COD"


class PaymentStatus(StrEnum):
    PAID = "PAID"
    COD_PENDING = "COD_PENDING"
    COD_COLLECTED = "COD_COLLECTED"


class CustomerOrder(Base):
    __tablename__ = "customer_order"
    __table_args__ = (
        one_of("status", OrderStatus, "ck_order_status"),
        one_of("payment_method", PaymentMethod, "ck_order_payment_method"),
        CheckConstraint("subtotal_paise >= 0", name="ck_order_subtotal"),
        CheckConstraint("discount_paise >= 0", name="ck_order_discount"),
        CheckConstraint("tax_paise >= 0", name="ck_order_tax"),
        CheckConstraint("shipping_paise >= 0", name="ck_order_shipping"),
        CheckConstraint("total_paise >= 0", name="ck_order_total"),
        Index("ix_order_customer", "customer_id", "placed_at"),
        Index("ix_order_status_placed", "status", "placed_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    order_number: Mapped[str] = mapped_column(String(20), unique=True)  # ORD-10023
    customer_id: Mapped[int] = mapped_column(ForeignKey("customer.id"))
    status: Mapped[str] = mapped_column(String(20), default=OrderStatus.CONFIRMED)
    payment_method: Mapped[str] = mapped_column(String(10))
    subtotal_paise: Mapped[int] = mapped_column(BigInteger)
    discount_paise: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    tax_paise: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    shipping_paise: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    total_paise: Mapped[int] = mapped_column(BigInteger)
    shipping_address: Mapped[dict[str, Any]] = mapped_column(JSONB)  # snapshot at order time
    placed_at: Mapped[datetime] = created_at_column()
    cancelled_at: Mapped[datetime | None] = mapped_column(TZDateTime)
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")

    __mapper_args__ = {"version_id_col": version}

    customer: Mapped["Customer"] = relationship()
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", order_by="OrderItem.id", cascade="all, delete-orphan"
    )
    payment: Mapped["Payment | None"] = relationship(back_populates="order", uselist=False)
    shipments: Mapped[list["Shipment"]] = relationship(
        back_populates="order", order_by="Shipment.id"
    )
    returns: Mapped[list["ReturnRequest"]] = relationship(
        back_populates="order", order_by="ReturnRequest.id"
    )


class OrderItem(Base):
    __tablename__ = "order_item"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_item_quantity"),
        CheckConstraint("unit_price_paise >= 0", name="ck_order_item_price"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("customer_order.id", ondelete="CASCADE"), index=True
    )
    variant_id: Mapped[int] = mapped_column(ForeignKey("product_variant.id"))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price_paise: Mapped[int] = mapped_column(BigInteger)  # copied at order time

    order: Mapped[CustomerOrder] = relationship(back_populates="items")
    variant: Mapped["ProductVariant"] = relationship()

    @property
    def amount_paise(self) -> int:
        return self.unit_price_paise * self.quantity


class Payment(Base):
    __tablename__ = "payment"
    __table_args__ = (
        one_of("method", PaymentMethod, "ck_payment_method"),
        one_of("status", PaymentStatus, "ck_payment_status"),
        CheckConstraint("amount_paise >= 0", name="ck_payment_amount"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("customer_order.id"), unique=True)
    method: Mapped[str] = mapped_column(String(10))
    amount_paise: Mapped[int] = mapped_column(BigInteger)
    gateway_ref: Mapped[str | None] = mapped_column(String(60))  # NULL for COD
    status: Mapped[str] = mapped_column(String(20))

    order: Mapped[CustomerOrder] = relationship(back_populates="payment")

from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.db.types import TZDateTime, created_at_column, one_of
from app.payments.status import RefundMethod, RefundStatus


class Refund(Base):
    __tablename__ = "refund"
    __table_args__ = (
        one_of("method", RefundMethod, "ck_refund_method"),
        one_of("status", RefundStatus, "ck_refund_status"),
        CheckConstraint("amount_paise >= 0", name="ck_refund_amount"),
        Index("ix_refund_status", "status", "updated_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("customer_order.id"), index=True)
    return_id: Mapped[int | None] = mapped_column(ForeignKey("return_request.id"), index=True)
    method: Mapped[str] = mapped_column(String(15))
    amount_paise: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(10), default=RefundStatus.INITIATED)
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    gateway_ref: Mapped[str | None] = mapped_column(String(60))
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True)  # same on every retry
    created_at: Mapped[datetime] = created_at_column()
    updated_at: Mapped[datetime] = mapped_column(
        TZDateTime, server_default=func.now(), onupdate=func.now()
    )
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")

    __mapper_args__ = {"version_id_col": version}

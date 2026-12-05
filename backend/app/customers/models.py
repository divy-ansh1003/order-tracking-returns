from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.db.types import created_at_column


class Customer(Base):
    __tablename__ = "customer"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    phone: Mapped[str] = mapped_column(String(10), unique=True)  # 10 digits, no +91
    name: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(254))
    created_at: Mapped[datetime] = created_at_column()


class StoreCreditEntry(Base):
    """One line in a customer's store credit ledger. Balance = sum of amount_paise."""

    __tablename__ = "store_credit_entry"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customer.id"), index=True)
    amount_paise: Mapped[int] = mapped_column(BigInteger)  # + credit, - spend
    reason: Mapped[str] = mapped_column(String(40))
    refund_id: Mapped[int | None] = mapped_column(ForeignKey("refund.id"), unique=True)
    created_at: Mapped[datetime] = created_at_column()

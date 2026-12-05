from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import AdminId, CustomerId
from app.customers.models import StoreCreditEntry
from app.db.session import get_db
from app.payments import service
from app.payments.models import Refund
from app.payments.status import RefundStatus

router = APIRouter()
Db = Annotated[Session, Depends(get_db)]


class CreditEntryOut(BaseModel):
    amount_paise: int
    reason: str
    created_at: datetime


class StoreCreditOut(BaseModel):
    balance_paise: int
    entries: list[CreditEntryOut]


class RefundOut(BaseModel):
    id: int
    order_id: int
    return_id: int | None
    method: str
    amount_paise: int
    status: str
    attempts: int
    gateway_ref: str | None
    updated_at: datetime


@router.get("/me/store-credit", response_model=StoreCreditOut, tags=["refunds"])
def my_store_credit(customer_id: CustomerId, db: Db) -> StoreCreditOut:
    entries = db.scalars(
        select(StoreCreditEntry)
        .where(StoreCreditEntry.customer_id == customer_id)
        .order_by(StoreCreditEntry.created_at.desc())
    )
    return StoreCreditOut(
        balance_paise=service.store_credit_balance(db, customer_id),
        entries=[
            CreditEntryOut(amount_paise=e.amount_paise, reason=e.reason, created_at=e.created_at)
            for e in entries
        ],
    )


def refund_out(refund: Refund) -> RefundOut:
    return RefundOut.model_validate(refund, from_attributes=True)


@router.get("/admin/refunds", response_model=list[RefundOut], tags=["admin"])
def admin_refunds(db: Db, _admin: AdminId, status: RefundStatus | None = None):
    query = select(Refund).order_by(Refund.updated_at.desc())
    if status:
        query = query.where(Refund.status == status)
    return [refund_out(refund) for refund in db.scalars(query)]


@router.post("/admin/refunds/{refund_id}/retry", response_model=RefundOut, tags=["admin"])
def retry_refund(refund_id: int, db: Db, admin_id: AdminId):
    """Try a FAILED refund again with the same idempotency key, so it can never pay twice."""
    return refund_out(service.retry_failed(db, refund_id, admin_id))

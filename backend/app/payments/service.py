"""Refunds: store credit (instant) or back to the original payment through the gateway,
retried safely with one idempotency key per refund (HLD "Receive a return and pay the refund")."""

import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit.models import ActorType, EntityType
from app.audit.service import record
from app.core.config import get_settings
from app.core.errors import ApiException, ErrorCode
from app.customers.models import StoreCreditEntry
from app.notifications.service import notify
from app.payments import gateway as gateway_module
from app.payments.models import Refund
from app.payments.status import RefundMethod, RefundStatus
from app.returns.models import ReturnRequest
from app.returns.status import ReturnStatus
from app.returns.transitions import move_return

log = logging.getLogger(__name__)

METHOD_WORDS = {
    RefundMethod.ORIGINAL: "original payment",
    RefundMethod.STORE_CREDIT: "store credit",
}


def start_refund(db: Session, ret: ReturnRequest) -> Refund:
    """Create the refund for a received return. Store credit is paid at once; an original-
    payment refund waits for process_refund(), called after this transaction commits."""
    refund = Refund(
        order_id=ret.order_id,
        return_id=ret.id,
        method=ret.refund_method,
        amount_paise=ret.estimated_refund_paise,
        status=RefundStatus.INITIATED,
        idempotency_key=f"refund-return-{ret.id}",  # the same key on every retry
    )
    db.add(refund)
    db.flush()
    record(db, EntityType.REFUND, refund.id, None, RefundStatus.INITIATED, ActorType.SYSTEM)
    move_return(db, ret, ReturnStatus.REFUND_INITIATED)

    if refund.method == RefundMethod.STORE_CREDIT:
        db.add(
            StoreCreditEntry(
                customer_id=ret.order.customer_id,
                amount_paise=refund.amount_paise,
                reason=f"Refund for {ret.rma_number}",
                refund_id=refund.id,
            )
        )
        mark_paid(db, refund, ret, reference=f"credit_{refund.id}")
    return refund


def process_refund(db: Session, refund_id: int) -> Refund:
    """Send an INITIATED refund to the gateway once. Safe to call again: the gateway sees
    the same idempotency key and never pays twice. Commits."""
    refund = db.scalar(select(Refund).where(Refund.id == refund_id).with_for_update())
    if refund is None or refund.status != RefundStatus.INITIATED:
        return refund
    ret = db.get(ReturnRequest, refund.return_id)
    payment_ref = ret.order.payment.gateway_ref if ret.order.payment else None

    result = gateway_module.gateway.refund(refund.idempotency_key, refund.amount_paise, payment_ref)
    refund.attempts += 1
    if result.success:
        mark_paid(db, refund, ret, reference=result.reference)
    elif refund.attempts >= get_settings().refund_max_retries:
        record(
            db,
            EntityType.REFUND,
            refund.id,
            refund.status,
            RefundStatus.FAILED,
            ActorType.SYSTEM,
            note=result.error,
        )
        refund.status = RefundStatus.FAILED
        log.warning("Refund %s failed after %s tries", refund.id, refund.attempts)
    db.commit()
    return refund


def mark_paid(db: Session, refund: Refund, ret: ReturnRequest, reference: str | None) -> None:
    record(db, EntityType.REFUND, refund.id, refund.status, RefundStatus.SUCCESS, ActorType.SYSTEM)
    refund.status = RefundStatus.SUCCESS
    refund.gateway_ref = reference
    move_return(db, ret, ReturnStatus.REFUNDED)
    notify(
        db,
        ret.order.customer_id,
        "REFUND_ISSUED",
        {
            "rma_number": ret.rma_number,
            "amount": f"{refund.amount_paise / 100:,.0f}",
            "method": METHOD_WORDS[RefundMethod(refund.method)],
        },
    )


def retry_pending(db: Session) -> int:
    """For the worker: try every INITIATED refund again. Returns how many were tried."""
    ids = list(db.scalars(select(Refund.id).where(Refund.status == RefundStatus.INITIATED)))
    db.rollback()
    for refund_id in ids:
        process_refund(db, refund_id)
    return len(ids)


def retry_failed(db: Session, refund_id: int, admin_id: int) -> Refund:
    """Admin button: put a FAILED refund back to INITIATED and try again (same key)."""
    refund = db.scalar(select(Refund).where(Refund.id == refund_id).with_for_update())
    if refund is None:
        raise ApiException(ErrorCode.NOT_FOUND, f"No refund {refund_id}")
    if refund.status != RefundStatus.FAILED:
        raise ApiException(ErrorCode.INVALID_TRANSITION, f"Refund is {refund.status}, not FAILED")
    record(
        db,
        EntityType.REFUND,
        refund.id,
        refund.status,
        RefundStatus.INITIATED,
        ActorType.ADMIN,
        admin_id,
        "Retried by admin",
    )
    refund.status = RefundStatus.INITIATED
    refund.attempts = 0
    db.commit()
    return process_refund(db, refund.id)


def store_credit_balance(db: Session, customer_id: int) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(StoreCreditEntry.amount_paise), 0)).where(
            StoreCreditEntry.customer_id == customer_id
        )
    )
    return int(total)

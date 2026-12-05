"""Returns (HLD "Create return" and "Receive a return" flows). Exchanges are out of the MVP."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.models import ActorType, EntityType, StatusHistory
from app.audit.service import record
from app.core import idempotency
from app.core.config import get_settings
from app.core.errors import ApiException, ErrorCode
from app.notifications.service import notify
from app.orders import service as orders
from app.orders.models import CustomerOrder, PaymentMethod
from app.payments import service as payments
from app.payments.models import Refund
from app.payments.status import RefundMethod, RefundStatus
from app.refund.calculator import OrderMoney, RefundBreakdown, ReturnLine, calculate_refund
from app.returns import eligibility
from app.returns.models import ReturnItem, ReturnRequest
from app.returns.reasons import CATEGORY, LABEL, ReturnReason
from app.returns.schemas import (
    CreateReturnIn,
    QuoteIn,
    QuoteOut,
    ReasonOut,
    RefundLineOut,
    ReturnItemOut,
    ReturnOptionItemOut,
    ReturnOptionsOut,
    ReturnOut,
    ReturnSummaryOut,
    TimelineOut,
)
from app.returns.status import ReturnStatus, ReturnType
from app.returns.transitions import move_return
from app.shipping import service as shipping
from app.shipping.models import Shipment
from app.shipping.status import ShipmentPurpose, ShipmentStatus

# ---- options and quote -------------------------------------------------------------------


def refund_methods(order: CustomerOrder) -> list[RefundMethod]:
    """Cash on delivery has no card or UPI to refund to, so it gets store credit only."""
    if order.payment_method == PaymentMethod.COD:
        return [RefundMethod.STORE_CREDIT]
    return [RefundMethod.ORIGINAL, RefundMethod.STORE_CREDIT]


def options(order: CustomerOrder, now: datetime) -> ReturnOptionsOut:
    checks = eligibility.check_order(order, now)
    return ReturnOptionsOut(
        order_number=order.order_number,
        items=[
            ReturnOptionItemOut(
                order_item_id=item.id,
                product_name=item.variant.product.name,
                variant=item.variant.label,
                quantity=item.quantity,
                unit_price_paise=item.unit_price_paise,
                returnable_quantity=checks[item.id].returnable_quantity,
                return_by=checks[item.id].return_by,
                reason_unavailable=checks[item.id].reason_unavailable,
            )
            for item in order.items
        ],
        reasons=[
            ReasonOut(code=reason, label=LABEL[reason], seller_fault=reason.is_seller_fault)
            for reason in ReturnReason
        ],
        refund_methods=refund_methods(order),
    )


def quote(order: CustomerOrder, body: QuoteIn, now: datetime) -> RefundBreakdown:
    """Checks every line is returnable, then calculates the refund. Saves nothing."""
    checks = eligibility.check_order(order, now)
    items = {item.id: item for item in order.items}
    seen: set[int] = set()
    lines: list[ReturnLine] = []
    for line in body.items:
        if line.order_item_id in seen:
            raise ApiException(ErrorCode.VALIDATION_FAILED, "items: each item only once")
        seen.add(line.order_item_id)
        item = items.get(line.order_item_id)
        if item is None:
            raise ApiException(ErrorCode.VALIDATION_FAILED, "items: not in this order")
        check = checks[item.id]
        if line.quantity > check.returnable_quantity:
            why = check.reason_unavailable or f"only {check.returnable_quantity} can be returned"
            raise ApiException(ErrorCode.NOT_ELIGIBLE, f"{item.variant.product.name}: {why}")
        lines.append(ReturnLine(item.id, item.unit_price_paise, line.quantity))

    settings = get_settings()
    return calculate_refund(
        OrderMoney(order.subtotal_paise, order.discount_paise, order.shipping_paise),
        lines,
        seller_fault=body.reason.is_seller_fault,
        return_fee_paise=settings.customer_fault_fee_paise,
        tax_rate_percent=settings.tax_rate_percent,
    )


def quote_out(breakdown: RefundBreakdown) -> QuoteOut:
    return QuoteOut(
        lines=[RefundLineOut(**line.__dict__) for line in breakdown.lines],
        return_fee_paise=breakdown.return_fee_paise,
        total_paise=breakdown.total_paise,
    )


# ---- create ------------------------------------------------------------------------------


def next_rma(db: Session) -> str:
    last = db.scalar(select(func.max(ReturnRequest.rma_number)))
    return f"RMA-{int(last.split('-')[1]) + 1 if last else 1001}"


def create_return(
    db: Session,
    customer_id: int,
    order_number: str,
    body: CreateReturnIn,
    key: str | None,
    now: datetime,
) -> dict:
    """One transaction: lock the order, check the key and eligibility, save the return and
    its pickup, queue the message, save the answer under the key. Any failure saves nothing."""
    order = orders.customer_order(db, customer_id, order_number, lock=True)
    body_hash = idempotency.request_hash(body.model_dump(mode="json") | {"order": order_number})
    if key:
        saved = idempotency.find(db, customer_id, key, body_hash, now)
        if saved is not None:
            db.rollback()
            return saved

    if body.refund_method not in refund_methods(order):
        raise ApiException(ErrorCode.NOT_ELIGIBLE, "Cash on delivery orders get store credit")
    breakdown = quote(order, body, now)

    ret = ReturnRequest(
        rma_number=next_rma(db),
        order=order,
        type=ReturnType.RETURN,
        status=ReturnStatus.REQUESTED,
        reason=body.reason,
        reason_category=CATEGORY[body.reason],
        comment=body.comment,
        refund_method=body.refund_method,
        estimated_refund_paise=breakdown.total_paise,
        created_at=now,
    )
    for line, refund in zip(body.items, breakdown.lines, strict=True):
        ret.items.append(
            ReturnItem(
                order_item_id=line.order_item_id,
                quantity=line.quantity,
                refund_paise=refund.refund_paise,
            )
        )
    db.add(ret)
    db.flush()
    record(
        db, EntityType.RETURN, ret.id, None, ReturnStatus.REQUESTED, ActorType.CUSTOMER, customer_id
    )
    move_return(db, ret, ReturnStatus.APPROVED, note="Eligible: approved automatically")

    pickup = shipping.create_pickup(
        db, order, ret, [(line.order_item_id, line.quantity) for line in body.items], now
    )
    notify(db, customer_id, "RETURN_APPROVED", {"rma_number": ret.rma_number, "awb": pickup.awb})

    response = return_out(db, ret).model_dump(mode="json")
    if key:
        idempotency.save(db, customer_id, key, body_hash, 201, response, now)
    try:
        db.commit()
    except IntegrityError:  # the same key arrived twice at the same moment
        db.rollback()
        saved = idempotency.find(db, customer_id, key, body_hash, now) if key else None
        if saved is None:
            raise
        return saved
    return response


# ---- after create: cancel, pickup, receive ------------------------------------------------


def customer_return(db: Session, customer_id: int, rma: str, lock: bool = False) -> ReturnRequest:
    ret = find_return(db, rma, lock)
    if ret.order.customer_id != customer_id:
        raise ApiException(ErrorCode.NOT_FOUND, f"No return {rma}")
    return ret


def find_return(db: Session, rma: str, lock: bool = False) -> ReturnRequest:
    query = select(ReturnRequest).where(ReturnRequest.rma_number == rma)
    if lock:
        query = query.with_for_update()
    ret = db.scalar(query)
    if ret is None:
        raise ApiException(ErrorCode.NOT_FOUND, f"No return {rma}")
    return ret


def pickup_of(ret: ReturnRequest) -> Shipment | None:
    return next((s for s in ret.shipments if s.purpose == ShipmentPurpose.RETURN_PICKUP), None)


def can_cancel(ret: ReturnRequest) -> bool:
    pickup = pickup_of(ret)
    return ret.status == ReturnStatus.APPROVED and (
        pickup is None or pickup.status == ShipmentStatus.CREATED
    )


def cancel(db: Session, customer_id: int, rma: str) -> ReturnRequest:
    ret = customer_return(db, customer_id, rma, lock=True)
    if not can_cancel(ret):
        raise ApiException(ErrorCode.INVALID_TRANSITION, "The courier has already picked it up")
    pickup = pickup_of(ret)
    if pickup is not None:
        db.delete(pickup)  # never collected, so nothing to track
    move_return(db, ret, ReturnStatus.CANCELLED, ActorType.CUSTOMER, customer_id)
    db.commit()
    db.refresh(ret)  # reload, so the deleted pickup is gone from ret.shipments too
    return ret


def on_pickup_event(db: Session, shipment: Shipment) -> None:
    """Called by the shipping module when a return's pickup parcel moves."""
    ret = shipment.return_request
    if shipment.status == ShipmentStatus.PICKED_UP and ret.status == ReturnStatus.APPROVED:
        move_return(db, ret, ReturnStatus.PICKED_UP)
        notify(db, ret.order.customer_id, "RETURN_PICKED_UP", {"rma_number": ret.rma_number})
    elif shipment.status == ShipmentStatus.DELIVERED and ret.status == ReturnStatus.PICKED_UP:
        receive(db, ret)  # delivered to our warehouse


def receive(db: Session, ret: ReturnRequest, admin_id: int | None = None) -> None:
    actor = ActorType.ADMIN if admin_id else ActorType.SYSTEM
    move_return(db, ret, ReturnStatus.RECEIVED, actor, admin_id, "Reached the warehouse")
    notify(db, ret.order.customer_id, "RETURN_RECEIVED", {"rma_number": ret.rma_number})
    payments.start_refund(db, ret)


def pay_pending_refunds(db: Session, return_id: int) -> None:
    """After the receiving transaction commits, send any original-payment refund."""
    ids = db.scalars(
        select(Refund.id).where(
            Refund.return_id == return_id, Refund.status == RefundStatus.INITIATED
        )
    )
    for refund_id in list(ids):
        payments.process_refund(db, refund_id)


def admin_receive(db: Session, rma: str, accept: bool, reason: str | None, admin_id: int):
    ret = find_return(db, rma, lock=True)
    if accept:
        receive(db, ret, admin_id)
    else:
        if not reason:
            raise ApiException(ErrorCode.VALIDATION_FAILED, "reason: say why it is rejected")
        if ret.status == ReturnStatus.PICKED_UP:  # it has to arrive before it can be inspected
            move_return(
                db, ret, ReturnStatus.RECEIVED, ActorType.ADMIN, admin_id, "Reached the warehouse"
            )
        move_return(db, ret, ReturnStatus.REJECTED, ActorType.ADMIN, admin_id, reason)
        ret.rejection_reason = reason
        notify(
            db,
            ret.order.customer_id,
            "RETURN_REJECTED",
            {"rma_number": ret.rma_number, "reason": reason},
        )
    db.commit()
    pay_pending_refunds(db, ret.id)
    db.refresh(ret)
    return ret


# ---- views -------------------------------------------------------------------------------


def return_out(db: Session, ret: ReturnRequest) -> ReturnOut:
    history = db.scalars(
        select(StatusHistory)
        .where(StatusHistory.entity_type == EntityType.RETURN, StatusHistory.entity_id == ret.id)
        .order_by(StatusHistory.id)
    )
    refund = db.scalar(select(Refund).where(Refund.return_id == ret.id))
    pickup = pickup_of(ret)
    return ReturnOut(
        rma_number=ret.rma_number,
        order_number=ret.order.order_number,
        status=ret.status,
        reason=ret.reason,
        reason_label=LABEL[ReturnReason(ret.reason)],
        refund_method=ret.refund_method,
        estimated_refund_paise=ret.estimated_refund_paise,
        refund_status=refund.status if refund else None,
        items=[
            ReturnItemOut(
                order_item_id=line.order_item_id,
                product_name=line.order_item.variant.product.name,
                variant=line.order_item.variant.label,
                quantity=line.quantity,
                refund_paise=line.refund_paise,
            )
            for line in ret.items
        ],
        pickup=shipping.shipment_out(pickup) if pickup else None,
        timeline=[TimelineOut(status=h.to_status, at=h.created_at, note=h.note) for h in history],
        created_at=ret.created_at,
        can_cancel=can_cancel(ret),
    )


def summary(ret: ReturnRequest) -> ReturnSummaryOut:
    return ReturnSummaryOut(
        rma_number=ret.rma_number,
        order_number=ret.order.order_number,
        status=ret.status,
        estimated_refund_paise=ret.estimated_refund_paise,
        created_at=ret.created_at,
    )


def admin_list(db: Session, status: str | None) -> list[ReturnSummaryOut]:
    query = select(ReturnRequest).order_by(ReturnRequest.created_at)
    if status:
        query = query.where(ReturnRequest.status == status)
    return [summary(ret) for ret in db.scalars(query)]

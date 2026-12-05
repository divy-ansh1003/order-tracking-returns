"""Shipments and courier events (HLD "Courier event" flow)."""

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.models import ActorType, EntityType
from app.audit.service import record
from app.core.config import get_settings
from app.core.errors import ApiException, ErrorCode
from app.notifications.service import notify
from app.orders import rollup
from app.orders.models import CustomerOrder
from app.orders.status import OrderStatus
from app.shipping.models import Shipment, ShipmentItem, TrackingEvent
from app.shipping.schemas import CourierEventIn, EventOut, ShipmentOut
from app.shipping.status import ShipmentPurpose, ShipmentStatus

if TYPE_CHECKING:
    from app.returns.models import ReturnRequest

S = ShipmentStatus

# Messages sent to the customer for delivery parcels, by the status just reached.
ORDER_MESSAGES = {
    S.PICKED_UP: "SHIPMENT_PICKED_UP",
    S.OUT_FOR_DELIVERY: "SHIPMENT_OUT_FOR_DELIVERY",
    S.DELIVERED: "SHIPMENT_DELIVERED",
    S.DELIVERY_FAILED: "SHIPMENT_DELIVERY_FAILED",
    S.RTO_IN_TRANSIT: "SHIPMENT_RETURNING",
}


@dataclass(frozen=True)
class EventResult:
    applied: bool
    duplicate: bool
    status: str


# ---- packing ---------------------------------------------------------------------------


def new_awb(db: Session) -> str:
    while True:
        awb = f"SX{secrets.randbelow(900_000) + 100_000}"
        if db.scalar(select(Shipment.id).where(Shipment.awb == awb)) is None:
            return awb


def pack_shipment(
    db: Session,
    order: CustomerOrder,
    lines: list[tuple[int, int]],
    admin_id: int,
    now: datetime,
) -> Shipment:
    """Put (order_item_id, quantity) lines of an order into a new delivery shipment."""
    if order.status == OrderStatus.CANCELLED:
        raise ApiException(ErrorCode.INVALID_TRANSITION, "This order is cancelled")
    items = {item.id: item for item in order.items}
    already = packed_quantities(order)
    shipment = Shipment(
        awb=new_awb(db),
        order=order,
        purpose=ShipmentPurpose.ORDER,
        status=S.CREATED,
        promised_date=(now + timedelta(days=3)).date(),
        created_at=now,
    )
    for item_id, quantity in lines:
        item = items.get(item_id)
        if item is None:
            raise ApiException(ErrorCode.VALIDATION_FAILED, f"Item {item_id} is not in this order")
        left = item.quantity - already.get(item_id, 0)
        if quantity > left:
            raise ApiException(
                ErrorCode.NOT_ELIGIBLE, f"Only {left} of item {item_id} is left to pack"
            )
        shipment.items.append(ShipmentItem(order_item=item, quantity=quantity))
    db.add(shipment)
    db.flush()
    record(
        db, EntityType.SHIPMENT, shipment.id, None, S.CREATED, ActorType.ADMIN, admin_id, "Packed"
    )
    return shipment


def create_pickup(
    db: Session,
    order: CustomerOrder,
    ret: "ReturnRequest",
    lines: list[tuple[int, int]],
    now: datetime,
) -> Shipment:
    """A reverse shipment: the courier collects returned items from the customer."""
    shipment = Shipment(
        awb=new_awb(db),
        order=order,
        return_request=ret,
        purpose=ShipmentPurpose.RETURN_PICKUP,
        status=S.CREATED,
        promised_date=(now + timedelta(days=1)).date(),
        created_at=now,
    )
    for item_id, quantity in lines:
        shipment.items.append(ShipmentItem(order_item_id=item_id, quantity=quantity))
    db.add(shipment)
    db.flush()
    record(
        db,
        EntityType.SHIPMENT,
        shipment.id,
        None,
        S.CREATED,
        ActorType.SYSTEM,
        note="Pickup booked",
    )
    return shipment


def packed_quantities(order: CustomerOrder) -> dict[int, int]:
    """How much of each order item is already in a delivery shipment."""
    packed: dict[int, int] = {}
    for shipment in order.shipments:
        if shipment.purpose == ShipmentPurpose.ORDER:
            for line in shipment.items:
                packed[line.order_item_id] = packed.get(line.order_item_id, 0) + line.quantity
    return packed


# ---- courier events --------------------------------------------------------------------


def is_allowed(shipment: Shipment, target: S) -> bool:
    current = S(shipment.status)
    if not current.can_transition_to(target):
        return False
    out_of_attempts = shipment.attempts >= get_settings().max_delivery_attempts
    # After the last failed attempt the parcel must go back (RTO), not out again.
    last_attempt_failed = current is S.DELIVERY_FAILED and out_of_attempts
    return not (last_attempt_failed and target is S.OUT_FOR_DELIVERY)


def apply_event(db: Session, event: CourierEventIn) -> EventResult:
    """Store every event; apply it only if it is new, on time and a valid next step."""
    shipment = db.scalar(select(Shipment).where(Shipment.awb == event.awb).with_for_update())
    if shipment is None:
        raise ApiException(ErrorCode.NOT_FOUND, f"No shipment {event.awb}")

    seen = select(TrackingEvent.id).where(TrackingEvent.courier_event_id == event.event_id)
    if db.scalar(seen) is not None:
        return EventResult(applied=False, duplicate=True, status=shipment.status)

    late = shipment.last_event_at is not None and event.occurred_at <= shipment.last_event_at
    applied = not late and is_allowed(shipment, event.code)
    db.add(
        TrackingEvent(
            shipment=shipment,
            courier_event_id=event.event_id,
            code=event.code,
            city=event.city,
            note=event.note,
            occurred_at=event.occurred_at,
            applied=applied,
            raw=event.model_dump(mode="json"),
        )
    )
    if applied:
        move_shipment(db, shipment, event)
    try:
        db.commit()
    except IntegrityError:  # the same event arrived twice at the same moment
        db.rollback()
        shipment = db.scalar(select(Shipment).where(Shipment.awb == event.awb))
        return EventResult(applied=False, duplicate=True, status=shipment.status)
    if applied and shipment.purpose == ShipmentPurpose.RETURN_PICKUP:
        from app.returns import service as returns

        returns.pay_pending_refunds(db, shipment.return_id)  # gateway call after the commit
    return EventResult(applied=applied, duplicate=False, status=shipment.status)


def move_shipment(db: Session, shipment: Shipment, event: CourierEventIn) -> None:
    previous = shipment.status
    shipment.status = event.code
    shipment.last_event_at = event.occurred_at
    if event.code is S.DELIVERY_FAILED:
        shipment.attempts += 1
    if event.code is S.DELIVERED:
        shipment.delivered_at = event.occurred_at
    record(
        db,
        EntityType.SHIPMENT,
        shipment.id,
        previous,
        event.code,
        ActorType.COURIER,
        note=event.note,
    )

    order = shipment.order
    if shipment.purpose == ShipmentPurpose.ORDER:
        rollup.recalculate(db, order)
        template = ORDER_MESSAGES.get(event.code)
        if template:
            notify(
                db,
                order.customer_id,
                template,
                {
                    "order_number": order.order_number,
                    "awb": shipment.awb,
                    "reason": event.note or "no one was available",
                    "attempts": shipment.attempts,
                },
            )
    elif shipment.purpose == ShipmentPurpose.RETURN_PICKUP:
        from app.returns import service as returns  # imported here: returns imports shipping

        returns.on_pickup_event(db, shipment)


# ---- views -----------------------------------------------------------------------------


def events_out(shipment: Shipment) -> list[EventOut]:
    return [
        EventOut(code=e.code, city=e.city, note=e.note, at=e.occurred_at)
        for e in shipment.events
        if e.applied
    ]


def shipment_out(shipment: Shipment) -> ShipmentOut:
    return ShipmentOut(
        awb=shipment.awb,
        purpose=shipment.purpose,
        status=shipment.status,
        courier=shipment.courier,
        attempts=shipment.attempts,
        promised_date=shipment.promised_date,
        delivered_at=shipment.delivered_at,
        items=[{"order_item_id": i.order_item_id, "quantity": i.quantity} for i in shipment.items],
        events=events_out(shipment),
    )

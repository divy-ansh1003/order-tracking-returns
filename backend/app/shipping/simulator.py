"""Plays the courier for demos and tests. It signs a real event and passes it through
webhook.handle(), exactly the code path a real courier's HTTP call takes."""

import secrets
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiException, ErrorCode
from app.shipping import service, webhook
from app.shipping.models import Shipment
from app.shipping.schemas import CourierEventIn
from app.shipping.status import ShipmentPurpose, ShipmentStatus

S = ShipmentStatus

HAPPY_PATH = {
    S.CREATED: S.PICKED_UP,
    S.PICKED_UP: S.IN_TRANSIT,
    S.IN_TRANSIT: S.OUT_FOR_DELIVERY,
    S.OUT_FOR_DELIVERY: S.DELIVERED,
    S.DELIVERY_FAILED: S.OUT_FOR_DELIVERY,
    S.RTO_IN_TRANSIT: S.RTO_DELIVERED,
}

CITY_TO_CUSTOMER = {
    S.PICKED_UP: "Mumbai",
    S.IN_TRANSIT: "Pune hub",
    S.OUT_FOR_DELIVERY: "Pune",
    S.DELIVERED: "Pune",
    S.DELIVERY_FAILED: "Pune",
    S.RTO_IN_TRANSIT: "Pune hub",
    S.RTO_DELIVERED: "Mumbai warehouse",
}
CITY_TO_WAREHOUSE = {
    S.PICKED_UP: "Pune",
    S.IN_TRANSIT: "Mumbai hub",
    S.OUT_FOR_DELIVERY: "Mumbai",
    S.DELIVERED: "Mumbai warehouse",
}


def next_code(shipment: Shipment) -> S:
    current = S(shipment.status)
    out_of_attempts = shipment.attempts >= get_settings().max_delivery_attempts
    if current is S.DELIVERY_FAILED and out_of_attempts:
        return S.RTO_IN_TRANSIT
    if current not in HAPPY_PATH:
        raise ApiException(ErrorCode.INVALID_TRANSITION, f"Shipment is already {current}")
    return HAPPY_PATH[current]


def simulate(
    db: Session, shipment: Shipment, code: S | None, note: str | None, now: datetime
) -> service.EventResult:
    target = code or next_code(shipment)
    # Two clicks in the same instant must still be in order, or the second looks "late".
    if shipment.last_event_at is not None and now <= shipment.last_event_at:
        now = shipment.last_event_at + timedelta(milliseconds=1)
    cities = CITY_TO_WAREHOUSE if shipment.purpose == ShipmentPurpose.RETURN_PICKUP else {}
    event = CourierEventIn(
        event_id=f"sim_{secrets.token_hex(8)}",
        awb=shipment.awb,
        code=target,
        city=cities.get(target) or CITY_TO_CUSTOMER.get(target),
        note=note or ("Customer not available" if target is S.DELIVERY_FAILED else None),
        occurred_at=now,
    )
    raw = event.model_dump_json().encode()
    timestamp = int(now.timestamp())
    return webhook.handle(db, raw, str(timestamp), webhook.sign(raw, timestamp), now)

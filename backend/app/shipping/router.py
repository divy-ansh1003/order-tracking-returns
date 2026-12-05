from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import AdminId
from app.core.clock import Now, get_now
from app.core.errors import ApiException, ErrorCode
from app.db.session import get_db
from app.shipping import service, simulator, webhook
from app.shipping.models import Shipment
from app.shipping.schemas import CourierEventResult, PublicTrackingOut, SimulateIn

router = APIRouter()
Db = Annotated[Session, Depends(get_db)]
Clock = Annotated[Now, Depends(get_now)]


def _result(result: service.EventResult) -> CourierEventResult:
    return CourierEventResult(
        applied=result.applied, duplicate=result.duplicate, shipment_status=result.status
    )


def _shipment(db: Session, awb: str) -> Shipment:
    shipment = db.scalar(select(Shipment).where(Shipment.awb == awb))
    if shipment is None:
        raise ApiException(ErrorCode.NOT_FOUND, f"No shipment {awb}")
    return shipment


@router.post("/webhooks/courier", response_model=CourierEventResult, tags=["courier"])
async def courier_webhook(
    request: Request,
    db: Db,
    now: Clock,
    x_courier_timestamp: Annotated[str | None, Header()] = None,
    x_courier_signature: Annotated[str | None, Header()] = None,
) -> CourierEventResult:
    """Courier tracking events. Duplicates and late events reply 200 but change nothing."""
    raw = await request.body()
    return _result(webhook.handle(db, raw, x_courier_timestamp, x_courier_signature, now()))


@router.get("/track/{awb}", response_model=PublicTrackingOut, tags=["tracking"])
def public_tracking(awb: str, db: Db) -> PublicTrackingOut:
    shipment = _shipment(db, awb)
    return PublicTrackingOut(
        awb=shipment.awb,
        status=shipment.status,
        courier=shipment.courier,
        promised_date=shipment.promised_date,
        delivered_at=shipment.delivered_at,
        events=service.events_out(shipment),
    )


@router.post("/admin/shipments/{awb}/simulate", response_model=CourierEventResult, tags=["admin"])
def simulate_event(
    awb: str, body: SimulateIn, db: Db, now: Clock, _admin: AdminId
) -> CourierEventResult:
    """Plays the courier: sends the next event (or the chosen one) through the webhook."""
    return _result(simulator.simulate(db, _shipment(db, awb), body.code, body.note, now()))

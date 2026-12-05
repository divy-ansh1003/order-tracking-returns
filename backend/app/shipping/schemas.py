from datetime import date, datetime

from pydantic import BaseModel, Field

from app.shipping.status import ShipmentStatus

COURIER_CODES = [s for s in ShipmentStatus if s is not ShipmentStatus.CREATED]


class CourierEventIn(BaseModel):
    """What the courier posts to the webhook (and what the simulator sends)."""

    event_id: str = Field(min_length=1, max_length=64, examples=["evt_7d1c2a"])
    awb: str = Field(examples=["SX100046"])
    code: ShipmentStatus = Field(examples=["OUT_FOR_DELIVERY"])
    city: str | None = Field(default=None, max_length=80)
    note: str | None = Field(default=None, max_length=200)
    occurred_at: datetime


class CourierEventResult(BaseModel):
    received: bool = True
    applied: bool
    duplicate: bool = False
    shipment_status: str


class EventOut(BaseModel):
    code: str
    city: str | None
    note: str | None
    at: datetime


class ShipmentLineOut(BaseModel):
    order_item_id: int
    quantity: int


class ShipmentOut(BaseModel):
    awb: str
    purpose: str
    status: str
    courier: str
    attempts: int
    promised_date: date | None
    delivered_at: datetime | None
    items: list[ShipmentLineOut]
    events: list[EventOut]


class PublicTrackingOut(BaseModel):
    """No name, phone, address or order number: anyone with the AWB can see this."""

    awb: str
    status: str
    courier: str
    promised_date: date | None
    delivered_at: datetime | None
    events: list[EventOut]


class PackLineIn(BaseModel):
    order_item_id: int
    quantity: int = Field(ge=1)


class PackIn(BaseModel):
    items: list[PackLineIn] = Field(min_length=1)


class SimulateIn(BaseModel):
    code: ShipmentStatus | None = Field(
        default=None, description="Leave empty for the next normal step"
    )
    note: str | None = Field(default=None, examples=["Customer not available"])

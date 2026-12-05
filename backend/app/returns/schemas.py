from datetime import date, datetime

from pydantic import BaseModel, Field

from app.payments.status import RefundMethod
from app.returns.reasons import ReturnReason
from app.shipping.schemas import ShipmentOut


class ReturnOptionItemOut(BaseModel):
    order_item_id: int
    product_name: str
    variant: str
    quantity: int
    unit_price_paise: int
    returnable_quantity: int
    return_by: date | None
    reason_unavailable: str | None


class ReasonOut(BaseModel):
    code: ReturnReason
    label: str
    seller_fault: bool


class ReturnOptionsOut(BaseModel):
    order_number: str
    items: list[ReturnOptionItemOut]
    reasons: list[ReasonOut]
    refund_methods: list[RefundMethod]


class ReturnLineIn(BaseModel):
    order_item_id: int
    quantity: int = Field(ge=1)


class QuoteIn(BaseModel):
    reason: ReturnReason
    items: list[ReturnLineIn] = Field(min_length=1)


class CreateReturnIn(QuoteIn):
    refund_method: RefundMethod
    comment: str | None = Field(default=None, max_length=300)


class RefundLineOut(BaseModel):
    order_item_id: int
    item_amount_paise: int
    discount_share_paise: int
    tax_share_paise: int
    shipping_share_paise: int
    refund_paise: int


class QuoteOut(BaseModel):
    lines: list[RefundLineOut]
    return_fee_paise: int
    total_paise: int


class ReturnItemOut(BaseModel):
    order_item_id: int
    product_name: str
    variant: str
    quantity: int
    refund_paise: int


class TimelineOut(BaseModel):
    status: str
    at: datetime
    note: str | None


class ReturnOut(BaseModel):
    rma_number: str
    order_number: str
    status: str
    reason: str
    reason_label: str
    refund_method: str | None
    estimated_refund_paise: int
    refund_status: str | None
    items: list[ReturnItemOut]
    pickup: ShipmentOut | None
    timeline: list[TimelineOut]
    created_at: datetime
    can_cancel: bool


class ReturnSummaryOut(BaseModel):
    rma_number: str
    order_number: str
    status: str
    estimated_refund_paise: int
    created_at: datetime


class ReceiveIn(BaseModel):
    accept: bool = True
    reason: str | None = Field(
        default=None, max_length=300, examples=["Item worn and tags removed"]
    )

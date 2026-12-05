from datetime import datetime

from pydantic import BaseModel, Field

from app.orders.models import PaymentMethod
from app.returns.schemas import ReturnSummaryOut
from app.shipping.schemas import ShipmentOut


class OrderSummaryOut(BaseModel):
    order_number: str
    status: str
    placed_at: datetime
    payment_method: str
    total_paise: int
    item_count: int


class OrderItemOut(BaseModel):
    order_item_id: int
    product_name: str
    variant: str
    sku: str
    quantity: int
    unit_price_paise: int
    returnable: bool
    packed_quantity: int


class TotalsOut(BaseModel):
    subtotal_paise: int
    discount_paise: int
    tax_paise: int
    shipping_paise: int
    total_paise: int


class OrderDetailOut(BaseModel):
    order_number: str
    status: str
    placed_at: datetime
    payment_method: str
    totals: TotalsOut
    items: list[OrderItemOut]
    shipments: list[ShipmentOut]  # delivery parcels; return pickups are on each return
    returns: list[ReturnSummaryOut]


class AdminOrderDetailOut(OrderDetailOut):
    customer_name: str | None
    customer_phone_masked: str
    city: str | None


class Page[T](BaseModel):
    items: list[T]
    page: int
    page_size: int
    total: int


class TestOrderLineIn(BaseModel):
    sku: str = Field(examples=["SHIRT-BLU-M"])
    quantity: int = Field(ge=1, le=10)


class TestOrderIn(BaseModel):
    """Stands in for checkout: create an order for a customer (made if new)."""

    customer_phone: str = Field(examples=["9876543210"])
    customer_name: str | None = Field(default=None, examples=["Priya Sharma"])
    payment_method: PaymentMethod = PaymentMethod.UPI
    items: list[TestOrderLineIn] = Field(min_length=1)
    discount_paise: int = Field(default=0, ge=0)
    shipping_paise: int = Field(default=0, ge=0)

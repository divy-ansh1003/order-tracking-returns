from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth.deps import AdminId, CustomerId
from app.core.clock import Now, get_now
from app.db.session import get_db
from app.orders import service
from app.orders.schemas import (
    AdminOrderDetailOut,
    OrderDetailOut,
    OrderSummaryOut,
    Page,
    TestOrderIn,
)
from app.orders.status import OrderStatus
from app.shipping import service as shipping
from app.shipping.schemas import PackIn, ShipmentOut

router = APIRouter()
Db = Annotated[Session, Depends(get_db)]
Clock = Annotated[Now, Depends(get_now)]


@router.get("/me/orders", response_model=list[OrderSummaryOut], tags=["orders"])
def my_orders(customer_id: CustomerId, db: Db) -> list[OrderSummaryOut]:
    return service.customer_orders(db, customer_id)


@router.get("/me/orders/{order_number}", response_model=OrderDetailOut, tags=["orders"])
def my_order(order_number: str, customer_id: CustomerId, db: Db) -> OrderDetailOut:
    return service.detail(service.customer_order(db, customer_id, order_number))


@router.get("/admin/orders", response_model=Page[OrderSummaryOut], tags=["admin"])
def admin_orders(
    db: Db,
    _admin: AdminId,
    status: OrderStatus | None = None,
    search: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page[OrderSummaryOut]:
    items, total = service.admin_list(db, status, search, page, page_size)
    return Page(items=items, page=page, page_size=page_size, total=total)


@router.get("/admin/orders/{order_number}", response_model=AdminOrderDetailOut, tags=["admin"])
def admin_order(order_number: str, db: Db, _admin: AdminId) -> AdminOrderDetailOut:
    return service.admin_detail(service.find_order(db, order_number))


@router.post("/admin/orders", response_model=AdminOrderDetailOut, status_code=201, tags=["admin"])
def create_test_order(
    body: TestOrderIn, db: Db, now: Clock, _admin: AdminId
) -> AdminOrderDetailOut:
    """Stands in for checkout, so the demo can start from a fresh order."""
    return service.admin_detail(service.create_test_order(db, body, now()))


@router.post(
    "/admin/orders/{order_number}/shipments",
    response_model=ShipmentOut,
    status_code=201,
    tags=["admin"],
)
def pack_shipment(
    order_number: str, body: PackIn, db: Db, now: Clock, admin_id: AdminId
) -> ShipmentOut:
    """Pack items of an order into a new parcel with its own tracking number (AWB)."""
    order = service.find_order(db, order_number, lock=True)
    lines = [(line.order_item_id, line.quantity) for line in body.items]
    shipment = shipping.pack_shipment(db, order, lines, admin_id, now())
    db.commit()
    return shipping.shipment_out(shipment)

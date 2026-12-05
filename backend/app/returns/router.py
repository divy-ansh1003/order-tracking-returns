from typing import Annotated

from fastapi import APIRouter, Depends, Header
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.auth.deps import AdminId, CustomerId
from app.core.clock import Now, get_now
from app.db.session import get_db
from app.orders import service as orders
from app.returns import service
from app.returns.schemas import (
    CreateReturnIn,
    QuoteIn,
    QuoteOut,
    ReceiveIn,
    ReturnOptionsOut,
    ReturnOut,
    ReturnSummaryOut,
)
from app.returns.status import ReturnStatus

router = APIRouter()
Db = Annotated[Session, Depends(get_db)]
Clock = Annotated[Now, Depends(get_now)]


@router.get(
    "/me/orders/{order_number}/return-options", response_model=ReturnOptionsOut, tags=["returns"]
)
def return_options(order_number: str, customer_id: CustomerId, db: Db, now: Clock):
    """What can be returned, until when, and where the money can go."""
    return service.options(orders.customer_order(db, customer_id, order_number), now())


@router.post("/me/orders/{order_number}/returns/quote", response_model=QuoteOut, tags=["returns"])
def return_quote(order_number: str, body: QuoteIn, customer_id: CustomerId, db: Db, now: Clock):
    """The refund breakdown before confirming. Saves nothing."""
    order = orders.customer_order(db, customer_id, order_number)
    return service.quote_out(service.quote(order, body, now()))


@router.post(
    "/me/orders/{order_number}/returns", response_model=ReturnOut, status_code=201, tags=["returns"]
)
def create_return(
    order_number: str,
    body: CreateReturnIn,
    customer_id: CustomerId,
    db: Db,
    now: Clock,
    idempotency_key: Annotated[str | None, Header(max_length=64)] = None,
):
    """Send an Idempotency-Key header (any unique string per attempt): a repeat with the same
    key returns the first answer instead of creating a second return."""
    body_out = service.create_return(db, customer_id, order_number, body, idempotency_key, now())
    return JSONResponse(status_code=201, content=body_out)


@router.get("/me/returns/{rma_number}", response_model=ReturnOut, tags=["returns"])
def my_return(rma_number: str, customer_id: CustomerId, db: Db):
    return service.return_out(db, service.customer_return(db, customer_id, rma_number))


@router.post("/me/returns/{rma_number}/cancel", response_model=ReturnOut, tags=["returns"])
def cancel_return(rma_number: str, customer_id: CustomerId, db: Db):
    """Only before the courier picks it up."""
    return service.return_out(db, service.cancel(db, customer_id, rma_number))


@router.get("/admin/returns", response_model=list[ReturnSummaryOut], tags=["admin"])
def admin_returns(db: Db, _admin: AdminId, status: ReturnStatus | None = None):
    return service.admin_list(db, status)


@router.get("/admin/returns/{rma_number}", response_model=ReturnOut, tags=["admin"])
def admin_return(rma_number: str, db: Db, _admin: AdminId):
    return service.return_out(db, service.find_return(db, rma_number))


@router.post("/admin/returns/{rma_number}/receive", response_model=ReturnOut, tags=["admin"])
def receive_return(rma_number: str, body: ReceiveIn, db: Db, admin_id: AdminId):
    """Mark the parcel received (starts the refund), or reject it with a reason."""
    ret = service.admin_receive(db, rma_number, body.accept, body.reason, admin_id)
    return service.return_out(db, ret)

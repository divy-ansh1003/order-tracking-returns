from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import AdminId, CustomerId
from app.db.session import get_db
from app.notifications.models import Notification
from app.notifications.templates import render

router = APIRouter()
Db = Annotated[Session, Depends(get_db)]


class MessageOut(BaseModel):
    id: int
    template: str
    text: str
    channel: str
    status: str
    created_at: datetime
    sent_at: datetime | None


class AdminMessageOut(MessageOut):
    customer_id: int
    attempts: int


def message_out(n: Notification) -> MessageOut:
    return MessageOut(
        id=n.id,
        template=n.template,
        text=render(n.template, n.payload),
        channel=n.channel,
        status=n.status,
        created_at=n.created_at,
        sent_at=n.sent_at,
    )


@router.get("/me/notifications", response_model=list[MessageOut], tags=["messages"])
def my_messages(customer_id: CustomerId, db: Db) -> list[MessageOut]:
    rows = db.scalars(
        select(Notification)
        .where(Notification.customer_id == customer_id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
    )
    return [message_out(n) for n in rows]


@router.get("/admin/notifications", response_model=list[AdminMessageOut], tags=["admin"])
def message_log(
    db: Db, _admin: AdminId, limit: Annotated[int, Query(ge=1, le=200)] = 50
) -> list[AdminMessageOut]:
    rows = db.scalars(select(Notification).order_by(Notification.id.desc()).limit(limit))
    return [
        AdminMessageOut(
            **message_out(n).model_dump(), customer_id=n.customer_id, attempts=n.attempts
        )
        for n in rows
    ]

"""Writes notifications to the outbox. Call inside the same transaction as the change,
so a message is only ever sent for something that was really saved (HLD "outbox")."""

from typing import Any

from sqlalchemy.orm import Session

from app.notifications.models import Channel, Notification


def notify(db: Session, customer_id: int, template: str, payload: dict[str, Any]) -> None:
    db.add(
        Notification(
            customer_id=customer_id, channel=Channel.SMS, template=template, payload=payload
        )
    )

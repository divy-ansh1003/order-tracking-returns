"""Idempotency keys: the same request sent twice (double click, retry on a slow network)
gets the first answer again instead of doing the work twice (HLD "Create return" step 1)."""

import hashlib
import json
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiException, ErrorCode
from app.core.models import IdempotencyRecord

KEEP_FOR = timedelta(hours=24)


def request_hash(body: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def find(
    db: Session, customer_id: int, key: str, body_hash: str, now: datetime
) -> dict[str, Any] | None:
    """The saved answer for this key, None if the key is new, 409 if the key was used
    for a different request."""
    record = db.scalar(
        select(IdempotencyRecord).where(
            IdempotencyRecord.customer_id == customer_id, IdempotencyRecord.key == key
        )
    )
    if record is None or record.created_at < now - KEEP_FOR:
        return None
    if record.request_hash != body_hash:
        raise ApiException(
            ErrorCode.IDEMPOTENCY_CONFLICT, "This Idempotency-Key was used for a different request"
        )
    return record.response_body


def save(
    db: Session,
    customer_id: int,
    key: str,
    body_hash: str,
    status_code: int,
    response: dict[str, Any],
    now: datetime,
) -> None:
    old = db.get(IdempotencyRecord, (customer_id, key))
    if old is not None:  # an expired record with the same key
        db.delete(old)
        db.flush()
    db.add(
        IdempotencyRecord(
            customer_id=customer_id,
            key=key,
            request_hash=body_hash,
            status_code=status_code,
            response_body=response,
            created_at=now,
        )
    )

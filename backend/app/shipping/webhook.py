"""Courier webhook security: HMAC-SHA256 signature over the timestamp and raw body.

Headers sent by the courier (and by our simulator):
    X-Courier-Timestamp: 1796548200            (Unix seconds)
    X-Courier-Signature: sha256=<hex digest>   of f"{timestamp}.{raw body}"
"""

import hashlib
import hmac
from datetime import datetime, timedelta

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiException, ErrorCode
from app.shipping import service
from app.shipping.schemas import CourierEventIn


def sign(raw_body: bytes, timestamp: int) -> str:
    message = f"{timestamp}.".encode() + raw_body
    digest = hmac.new(get_settings().courier_webhook_secret.encode(), message, hashlib.sha256)
    return "sha256=" + digest.hexdigest()


def verify(raw_body: bytes, timestamp_header: str | None, signature: str | None, now: datetime):
    try:
        timestamp = int(timestamp_header or "")
    except ValueError as exc:
        raise ApiException(ErrorCode.INVALID_SIGNATURE, "Missing or bad timestamp") from exc
    max_age = timedelta(minutes=get_settings().courier_event_max_age_minutes)
    if abs(now.timestamp() - timestamp) > max_age.total_seconds():
        raise ApiException(ErrorCode.INVALID_SIGNATURE, "Event is too old or from the future")
    if not signature or not hmac.compare_digest(signature, sign(raw_body, timestamp)):
        raise ApiException(ErrorCode.INVALID_SIGNATURE, "Signature does not match")


def handle(
    db: Session, raw_body: bytes, timestamp: str | None, signature: str | None, now: datetime
) -> service.EventResult:
    """The single entry point for courier events: real webhook calls and the simulator."""
    verify(raw_body, timestamp, signature, now)
    try:
        event = CourierEventIn.model_validate_json(raw_body)
    except ValidationError as exc:
        raise ApiException(ErrorCode.VALIDATION_FAILED, "Bad courier event body") from exc
    return service.apply_event(db, event)

"""Notification worker: a separate process that sends the outbox (HLD "Notifications outbox").

Run it with:  uv run python -m app.notifications.worker   (or the `worker` service in Compose)

Every few seconds it:
  1. takes PENDING notifications with SELECT ... FOR UPDATE SKIP LOCKED, so two workers
     never send the same message;
  2. "sends" each one (logs the SMS text; a real provider such as MSG91 would go here),
     marks it SENT, or FAILED after 3 tries;
  3. retries refunds the payment gateway hasn't confirmed yet.
"""

import logging
import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.config import get_settings
from app.db import models as _all_models  # noqa: F401  (loads all models)
from app.db.session import SessionLocal
from app.notifications.models import Notification, NotificationStatus
from app.notifications.templates import render

log = logging.getLogger("app.notifications.worker")
MAX_SEND_ATTEMPTS = 3
BATCH = 50


def deliver(notification: Notification) -> None:
    """Where an SMS or email provider would be called. Raise to signal a failure."""
    text = render(notification.template, notification.payload)
    log.info("SMS to customer %s: %s", notification.customer_id, text)


def send_pending(db: Session) -> int:
    """Send one batch of PENDING notifications. Returns how many were sent."""
    batch = db.scalars(
        select(Notification)
        .where(Notification.status == NotificationStatus.PENDING)
        .order_by(Notification.id)
        .limit(BATCH)
        .with_for_update(skip_locked=True)
    ).all()
    sent = 0
    for notification in batch:
        notification.attempts += 1
        try:
            deliver(notification)
        except Exception:
            log.exception("Sending notification %s failed", notification.id)
            if notification.attempts >= MAX_SEND_ATTEMPTS:
                notification.status = NotificationStatus.FAILED
            continue
        notification.status = NotificationStatus.SENT
        notification.sent_at = utc_now()
        sent += 1
    db.commit()
    return sent


def run_once() -> int:
    from app.payments.service import retry_pending

    with SessionLocal() as db:
        sent = send_pending(db)
        retry_pending(db)
    return sent


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    interval = get_settings().outbox_poll_seconds
    log.info("Notification worker started, checking every %s s", interval)
    while True:
        try:
            run_once()
        except Exception:  # a database blip must not stop the worker
            log.exception("Worker loop failed; trying again shortly")
        time.sleep(interval)


if __name__ == "__main__":
    main()

"""Notification worker: a separate process that sends outbox messages.

Run it with:  python -m app.notifications.worker   (or the `worker` service in Docker Compose)

For now it only proves the process runs. B-20 replaces send_pending() with the real loop:
pick PENDING notification rows with SELECT ... FOR UPDATE SKIP LOCKED, "send" each one
(log the SMS or email text), and mark it SENT or FAILED.
"""

import logging
import time

from app.core.config import get_settings

log = logging.getLogger("app.notifications.worker")


def send_pending() -> int:
    """Send every PENDING notification once. Returns how many were sent."""
    # TODO (B-20): read the outbox table and send.
    return 0


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    interval = get_settings().outbox_poll_seconds
    log.info("Notification worker started, polling every %s s", interval)
    while True:
        sent = send_pending()
        if sent:
            log.info("Sent %s notifications", sent)
        time.sleep(interval)


if __name__ == "__main__":
    main()

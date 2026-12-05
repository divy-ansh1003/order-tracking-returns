"""The notification worker sends the outbox."""

import pytest
from helpers import PRIYA, sign_in
from sqlalchemy import select

from app.notifications.models import Notification
from app.notifications.worker import send_pending

pytestmark = pytest.mark.integration


def test_worker_sends_pending_messages_once(api, seeded):
    from helpers import admin

    api.post("/api/v1/admin/shipments/SX100046/simulate", json={}, headers=admin(api))

    with seeded() as db:
        assert send_pending(db) == 1
        assert send_pending(db) == 0  # nothing left: never sent twice
        message = db.scalar(select(Notification))
        assert message.status == "SENT" and message.sent_at is not None

    inbox = api.get("/api/v1/me/notifications", headers=sign_in(api, PRIYA)).json()
    assert inbox[0]["text"] == "Out for delivery today: parcel SX100046 of order ORD-10023."

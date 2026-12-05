"""Packing, courier events and the order status rollup, on the real database.

These are the failure points from the HLD: duplicate events, late events, forged events.
"""

import json
from datetime import UTC, datetime, timedelta

import pytest
from helpers import admin, sign_in
from sqlalchemy import func, select

from app.orders.rollup import rolled_up_status
from app.orders.status import OrderStatus

pytestmark = pytest.mark.integration


def simulate(api, awb, code=None, note=None):
    body = {"code": code, "note": note}
    return api.post(f"/api/v1/admin/shipments/{awb}/simulate", json=body, headers=admin(api))


def post_event(api, event: dict, secret_ok: bool = True):
    """Posts a signed event to the webhook, like a real courier."""
    from app.shipping.webhook import sign

    raw = json.dumps(event).encode()
    timestamp = int(datetime.now(UTC).timestamp())
    signature = sign(raw, timestamp) if secret_ok else "sha256=" + "0" * 64
    headers = {
        "X-Courier-Timestamp": str(timestamp),
        "X-Courier-Signature": signature,
        "Content-Type": "application/json",
    }
    return api.post("/api/v1/webhooks/courier", content=raw, headers=headers)


def event(code, event_id="evt_1", awb="SX100046", minutes_ago=0):
    at = datetime.now(UTC) - timedelta(minutes=minutes_ago)
    return {
        "event_id": event_id,
        "awb": awb,
        "code": code,
        "city": "Pune",
        "occurred_at": at.isoformat(),
    }


def count(seeded, model, **where):
    with seeded() as db:
        query = select(func.count()).select_from(model)
        for key, value in where.items():
            query = query.where(getattr(model, key) == value)
        return db.scalar(query)


def test_priyas_jeans_fail_once_then_arrive_and_the_order_is_delivered(api, seeded):
    assert simulate(api, "SX100046").json()["shipment_status"] == "OUT_FOR_DELIVERY"
    failed = simulate(api, "SX100046", code="DELIVERY_FAILED").json()
    assert failed["shipment_status"] == "DELIVERY_FAILED"
    simulate(api, "SX100046")  # out for delivery again
    assert simulate(api, "SX100046").json()["shipment_status"] == "DELIVERED"

    order = api.get("/api/v1/me/orders/ORD-10023", headers=sign_in(api)).json()
    assert order["status"] == "DELIVERED"
    jeans = order["shipments"][1]
    assert jeans["attempts"] == 1
    assert "Customer not available" in [e["note"] for e in jeans["events"]]

    from app.notifications.models import Notification

    templates = []
    with seeded() as db:
        templates = [n.template for n in db.scalars(select(Notification).order_by(Notification.id))]
    assert templates == [
        "SHIPMENT_OUT_FOR_DELIVERY",
        "SHIPMENT_DELIVERY_FAILED",
        "SHIPMENT_OUT_FOR_DELIVERY",
        "SHIPMENT_DELIVERED",
    ]


def test_a_duplicate_event_changes_nothing(api, seeded):
    from app.notifications.models import Notification

    first = post_event(api, event("OUT_FOR_DELIVERY", "evt_dup")).json()
    second = post_event(api, event("OUT_FOR_DELIVERY", "evt_dup")).json()

    assert first == {
        "received": True,
        "applied": True,
        "duplicate": False,
        "shipment_status": "OUT_FOR_DELIVERY",
    }
    assert second["duplicate"] is True and second["applied"] is False
    assert count(seeded, Notification) == 1  # one SMS, not two


def test_a_late_event_is_stored_but_never_moves_the_parcel_backwards(api, seeded):
    from app.shipping.models import TrackingEvent

    post_event(api, event("OUT_FOR_DELIVERY", "evt_a"))
    post_event(api, event("DELIVERED", "evt_b"))
    late = post_event(api, event("IN_TRANSIT", "evt_c", minutes_ago=30)).json()

    assert late == {
        "received": True,
        "applied": False,
        "duplicate": False,
        "shipment_status": "DELIVERED",
    }
    assert count(seeded, TrackingEvent, courier_event_id="evt_c", applied=False) == 1


def test_a_skipped_step_is_not_applied(api):
    result = post_event(api, event("PICKED_UP", "evt_skip")).json()  # already in transit
    assert result["applied"] is False and result["shipment_status"] == "IN_TRANSIT"


def test_a_forged_event_is_refused(api):
    response = post_event(api, event("DELIVERED", "evt_forged"), secret_ok=False)
    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_SIGNATURE"


def test_three_failed_attempts_send_the_parcel_back(api):
    for _ in range(3):
        simulate(api, "SX100046")  # out for delivery
        simulate(api, "SX100046", code="DELIVERY_FAILED")
    result = simulate(api, "SX100046").json()  # next step after the 3rd failure
    assert result["shipment_status"] == "RTO_IN_TRANSIT"


def test_packing_creates_a_parcel_and_the_first_pickup_ships_the_order(api):
    order = api.get("/api/v1/admin/orders/ORD-10024", headers=admin(api)).json()
    kurta = order["items"][0]["order_item_id"]

    body = {"items": [{"order_item_id": kurta, "quantity": 1}]}
    parcel = api.post("/api/v1/admin/orders/ORD-10024/shipments", json=body, headers=admin(api))
    assert parcel.status_code == 201
    awb = parcel.json()["awb"]

    again = api.post("/api/v1/admin/orders/ORD-10024/shipments", json=body, headers=admin(api))
    assert again.json()["code"] == "NOT_ELIGIBLE"  # already packed

    simulate(api, awb)  # picked up
    order = api.get("/api/v1/admin/orders/ORD-10024", headers=admin(api)).json()
    assert order["status"] == "SHIPPED"


def test_public_tracking_shows_no_personal_data(api):
    body = api.get("/api/v1/track/SX100045").json()
    assert body["status"] == "DELIVERED"
    assert set(body) == {"awb", "status", "courier", "promised_date", "delivered_at", "events"}


@pytest.mark.parametrize(
    ("ordered", "picked_up", "delivered", "expected"),
    [
        (3, 0, 0, OrderStatus.CONFIRMED),
        (3, 2, 0, OrderStatus.PARTIALLY_SHIPPED),
        (3, 3, 0, OrderStatus.SHIPPED),
        (3, 3, 2, OrderStatus.PARTIALLY_DELIVERED),
        (3, 3, 3, OrderStatus.DELIVERED),
    ],
)
def test_rollup_rule(ordered, picked_up, delivered, expected):
    assert rolled_up_status(ordered, picked_up, delivered) == expected

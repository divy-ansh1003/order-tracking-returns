"""Returns and refunds on the real database, including the failure points:
double submit, two returns at once, a crash halfway through, and a failing payment gateway."""

import threading
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from helpers import PRIYA, RAHUL, admin, sign_in
from sqlalchemy import func, select

from app.core.models import IdempotencyRecord
from app.notifications.models import Notification
from app.payments import gateway as gateway_module
from app.payments.models import Refund
from app.returns.eligibility import deadline
from app.returns.models import ReturnRequest

pytestmark = pytest.mark.integration

ONE_SHIRT = {"reason": "SIZE_ISSUE", "refund_method": "ORIGINAL", "items": []}


@pytest.fixture(autouse=True)
def fresh_gateway(monkeypatch):
    fake = gateway_module.FakeGateway()
    monkeypatch.setattr(gateway_module, "gateway", fake)
    return fake


def shirt_id(api, headers) -> int:
    order = api.get("/api/v1/me/orders/ORD-10023", headers=headers).json()
    return order["items"][0]["order_item_id"]


def body(item_id, quantity=1, reason="SIZE_ISSUE", method="ORIGINAL"):
    return {
        "reason": reason,
        "refund_method": method,
        "items": [{"order_item_id": item_id, "quantity": quantity}],
    }


def create(api, headers, payload, key=None):
    extra = {"Idempotency-Key": key} if key else {}
    return api.post("/api/v1/me/orders/ORD-10023/returns", json=payload, headers=headers | extra)


def advance(api, awb, times=1):
    for _ in range(times):
        result = api.post(f"/api/v1/admin/shipments/{awb}/simulate", json={}, headers=admin(api))
    return result.json()


def count(seeded, model):
    with seeded() as db:
        return db.scalar(select(func.count()).select_from(model))


# ---- options and quote --------------------------------------------------------------------


def test_return_options_per_item(api):
    priya = sign_in(api)
    options = api.get("/api/v1/me/orders/ORD-10023/return-options", headers=priya).json()
    shirt, jeans = options["items"]

    assert shirt["returnable_quantity"] == 2 and shirt["return_by"] is not None
    assert (jeans["returnable_quantity"], jeans["reason_unavailable"]) == (0, "Not delivered yet")
    assert options["refund_methods"] == ["ORIGINAL", "STORE_CREDIT"]


def test_window_closed_and_non_returnable_items_are_explained(api):
    rahul = api.get("/api/v1/me/orders/ORD-10025/return-options", headers=sign_in(api, RAHUL))
    assert rahul.json()["items"][0]["reason_unavailable"].startswith("Return window closed on")

    ananya = sign_in(api, "9988776655")
    items = api.get("/api/v1/me/orders/ORD-10026/return-options", headers=ananya).json()["items"]
    assert [i["reason_unavailable"] for i in items] == [None, "This item can't be returned"]


def test_quote_matches_the_prd_worked_example(api):
    priya = sign_in(api)
    item = shirt_id(api, priya)
    url = "/api/v1/me/orders/ORD-10023/returns/quote"

    size = api.post(
        url,
        json={"reason": "SIZE_ISSUE", "items": [{"order_item_id": item, "quantity": 1}]},
        headers=priya,
    )
    damaged = api.post(
        url,
        json={"reason": "DAMAGED", "items": [{"order_item_id": item, "quantity": 1}]},
        headers=priya,
    )

    assert size.json()["total_paise"] == 101_200  # Rs 1,012
    assert damaged.json()["total_paise"] == 108_700  # Rs 1,087


def test_window_ends_at_midnight_india_time():
    ist = ZoneInfo("Asia/Kolkata")
    delivered = datetime(2026, 11, 25, 23, 30, tzinfo=ist)
    assert deadline(delivered, 7, ist) == datetime(2026, 12, 2, 23, 59, 59, tzinfo=ist)


def test_more_than_delivered_is_not_eligible(api):
    priya = sign_in(api)
    response = create(api, priya, body(shirt_id(api, priya), quantity=3))
    assert response.json()["code"] == "NOT_ELIGIBLE"


# ---- the happy path ------------------------------------------------------------------------


def test_priya_returns_a_shirt_and_gets_1012_back_on_upi(api, seeded, fresh_gateway):
    priya = sign_in(api)
    created = create(api, priya, body(shirt_id(api, priya)), key="k1")
    assert created.status_code == 201
    ret = created.json()
    assert (ret["rma_number"], ret["status"], ret["can_cancel"]) == ("RMA-1001", "APPROVED", True)
    assert ret["estimated_refund_paise"] == 101_200

    awb = ret["pickup"]["awb"]
    assert advance(api, awb)["shipment_status"] == "PICKED_UP"
    assert api.get("/api/v1/me/returns/RMA-1001", headers=priya).json()["status"] == "PICKED_UP"
    advance(api, awb, times=3)  # in transit, out for delivery, delivered to the warehouse

    ret = api.get("/api/v1/me/returns/RMA-1001", headers=priya).json()
    assert (ret["status"], ret["refund_status"]) == ("REFUNDED", "SUCCESS")
    assert [t["status"] for t in ret["timeline"]] == [
        "REQUESTED",
        "APPROVED",
        "PICKED_UP",
        "RECEIVED",
        "REFUND_INITIATED",
        "REFUNDED",
    ]
    assert fresh_gateway.calls == 1

    with seeded() as db:
        templates = [n.template for n in db.scalars(select(Notification).order_by(Notification.id))]
    assert templates == ["RETURN_APPROVED", "RETURN_PICKED_UP", "RETURN_RECEIVED", "REFUND_ISSUED"]
    inbox = api.get("/api/v1/me/notifications", headers=priya).json()
    assert inbox[0]["text"] == "Refund of Rs 1,012 for RMA-1001 sent to your original payment."


def test_store_credit_is_paid_the_moment_the_return_is_received(api, fresh_gateway):
    priya = sign_in(api)
    ret = create(api, priya, body(shirt_id(api, priya), method="STORE_CREDIT")).json()
    advance(api, ret["pickup"]["awb"])  # picked up
    received = api.post(
        "/api/v1/admin/returns/RMA-1001/receive", json={"accept": True}, headers=admin(api)
    ).json()

    assert received["status"] == "REFUNDED"
    credit = api.get("/api/v1/me/store-credit", headers=priya).json()
    assert credit["balance_paise"] == 101_200
    assert fresh_gateway.calls == 0  # store credit never touches the gateway


def test_cash_on_delivery_orders_get_store_credit_only(api):
    boss = admin(api)
    order = api.post(
        "/api/v1/admin/orders",
        json={
            "customer_phone": PRIYA,
            "payment_method": "COD",
            "items": [{"sku": "JEANS-30", "quantity": 1}],
        },
        headers=boss,
    ).json()
    number, item = order["order_number"], order["items"][0]["order_item_id"]
    parcel = api.post(
        f"/api/v1/admin/orders/{number}/shipments",
        json={"items": [{"order_item_id": item, "quantity": 1}]},
        headers=boss,
    ).json()
    advance(api, parcel["awb"], times=4)  # delivered

    priya = sign_in(api)
    options = api.get(f"/api/v1/me/orders/{number}/return-options", headers=priya).json()
    assert options["refund_methods"] == ["STORE_CREDIT"]
    refused = api.post(f"/api/v1/me/orders/{number}/returns", json=body(item), headers=priya)
    assert refused.json()["code"] == "NOT_ELIGIBLE"


# ---- failure points ------------------------------------------------------------------------


def test_double_submit_with_the_same_key_creates_one_return(api, seeded):
    priya = sign_in(api)
    payload = body(shirt_id(api, priya))
    first = create(api, priya, payload, key="double-click")
    second = create(api, priya, payload, key="double-click")

    assert first.status_code == second.status_code == 201
    assert first.json()["rma_number"] == second.json()["rma_number"] == "RMA-1001"
    assert count(seeded, ReturnRequest) == 1


def test_same_key_with_a_different_request_is_refused(api):
    priya = sign_in(api)
    item = shirt_id(api, priya)
    create(api, priya, body(item), key="k")
    response = create(api, priya, body(item, reason="CHANGED_MIND"), key="k")
    assert response.json()["code"] == "IDEMPOTENCY_CONFLICT"


def test_two_returns_at_the_same_moment_cannot_both_take_the_shirts(api, seeded):
    priya = sign_in(api)
    payload = body(shirt_id(api, priya), quantity=2)  # both shirts, twice
    results = []

    def send(key):
        results.append(create(TestClient(api.app), priya, payload, key=key).status_code)

    threads = [threading.Thread(target=send, args=(f"key-{n}",)) for n in (1, 2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(results) == [201, 409]  # the order row lock lets only one through
    assert count(seeded, ReturnRequest) == 1


def test_a_crash_halfway_saves_nothing(api, seeded, monkeypatch):
    from app.shipping import service as shipping

    def broken(*args, **kwargs):
        raise RuntimeError("courier booking is down")

    monkeypatch.setattr(shipping, "create_pickup", broken)
    priya = sign_in(api)
    payload = body(shirt_id(api, priya))

    assert create(api, priya, payload, key="retry-me").status_code == 500
    for model in (ReturnRequest, Notification, IdempotencyRecord):
        assert count(seeded, model) == 0  # rolled back: no return, no SMS, no saved answer

    monkeypatch.undo()
    assert create(api, priya, payload, key="retry-me").status_code == 201  # retry just works


def test_a_failing_gateway_is_retried_and_never_pays_twice(api, seeded, fresh_gateway, monkeypatch):
    from app.core.config import get_settings
    from app.payments import service as payments

    monkeypatch.setattr(get_settings(), "gateway_failure_rate", 1.0)  # every call fails
    priya = sign_in(api)
    ret = create(api, priya, body(shirt_id(api, priya))).json()
    advance(api, ret["pickup"]["awb"], times=4)  # delivered to the warehouse: 1st try fails

    with seeded() as db:  # the worker retries twice more, then gives up
        payments.retry_pending(db)
        payments.retry_pending(db)
        refund = db.scalar(select(Refund))
        assert (refund.status, refund.attempts) == ("FAILED", 3)

    failed = api.get("/api/v1/admin/refunds?status=FAILED", headers=admin(api)).json()
    assert len(failed) == 1

    monkeypatch.setattr(get_settings(), "gateway_failure_rate", 0.0)  # gateway is back
    retried = api.post(f"/api/v1/admin/refunds/{failed[0]['id']}/retry", headers=admin(api)).json()
    assert retried["status"] == "SUCCESS"
    retried_again = api.post(f"/api/v1/admin/refunds/{failed[0]['id']}/retry", headers=admin(api))
    assert retried_again.json()["code"] == "INVALID_TRANSITION"
    assert len(fresh_gateway.paid) == 1  # paid exactly once
    assert api.get("/api/v1/me/returns/RMA-1001", headers=priya).json()["status"] == "REFUNDED"


# ---- cancel, reject, privacy ---------------------------------------------------------------


def test_cancel_before_pickup_frees_the_shirt_again(api):
    priya = sign_in(api)
    item = shirt_id(api, priya)
    create(api, priya, body(item))

    cancelled = api.post("/api/v1/me/returns/RMA-1001/cancel", headers=priya).json()
    assert (cancelled["status"], cancelled["pickup"]) == ("CANCELLED", None)
    options = api.get("/api/v1/me/orders/ORD-10023/return-options", headers=priya).json()
    assert options["items"][0]["returnable_quantity"] == 2


def test_cancel_after_pickup_is_refused(api):
    priya = sign_in(api)
    ret = create(api, priya, body(shirt_id(api, priya))).json()
    advance(api, ret["pickup"]["awb"])  # picked up
    response = api.post("/api/v1/me/returns/RMA-1001/cancel", headers=priya)
    assert response.json()["code"] == "INVALID_TRANSITION"


def test_admin_can_reject_a_received_parcel_with_a_reason(api):
    priya = sign_in(api)
    ret = create(api, priya, body(shirt_id(api, priya))).json()
    advance(api, ret["pickup"]["awb"])
    rejected = api.post(
        "/api/v1/admin/returns/RMA-1001/receive",
        json={"accept": False, "reason": "Tags removed and item worn"},
        headers=admin(api),
    ).json()
    assert rejected["status"] == "REJECTED"
    assert "Tags removed" in api.get("/api/v1/me/notifications", headers=priya).json()[0]["text"]


def test_another_customers_return_looks_missing(api):
    priya = sign_in(api)
    create(api, priya, body(shirt_id(api, priya)))
    assert api.get("/api/v1/me/returns/RMA-1001", headers=sign_in(api, RAHUL)).status_code == 404


def test_order_detail_lists_its_returns(api):
    priya = sign_in(api)
    create(api, priya, body(shirt_id(api, priya)))
    order = api.get("/api/v1/me/orders/ORD-10023", headers=priya).json()
    assert [r["rma_number"] for r in order["returns"]] == ["RMA-1001"]
    assert len(order["shipments"]) == 2  # the pickup is on the return, not here


def test_server_clock_is_timezone_aware():
    assert datetime.now(UTC).tzinfo is not None

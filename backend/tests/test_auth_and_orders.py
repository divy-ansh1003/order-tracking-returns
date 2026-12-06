"""OTP sign-in, admin sign-in and the orders API, on the real database."""

import pytest
from helpers import PRIYA, RAHUL, admin, sign_in

pytestmark = pytest.mark.integration


def test_otp_sign_in_shows_priyas_orders(api):
    sent = api.post("/api/v1/auth/otp/request", json={"phone": "+91 98765 43210"}).json()
    assert sent["phone_masked"] == "******3210"
    assert len(sent["demo_code"]) == 6

    signed_in = api.post(
        "/api/v1/auth/otp/verify", json={"phone": PRIYA, "code": sent["demo_code"]}
    ).json()
    headers = {"Authorization": f"Bearer {signed_in['access_token']}"}
    orders = api.get("/api/v1/me/orders", headers=headers).json()

    assert signed_in["customer"]["name"] == "Priya Sharma"
    assert [o["order_number"] for o in orders] == ["ORD-10024", "ORD-10023"]  # newest first


def test_wrong_code_is_rejected_and_fifth_wrong_code_locks(api):
    api.post("/api/v1/auth/otp/request", json={"phone": PRIYA})
    codes = [
        api.post("/api/v1/auth/otp/verify", json={"phone": PRIYA, "code": "000000"}).json()["code"]
        for _ in range(5)
    ]
    assert codes == ["OTP_INVALID"] * 4 + ["OTP_LOCKED"]


def test_fourth_code_request_in_ten_minutes_is_rate_limited(api):
    statuses = [
        api.post("/api/v1/auth/otp/request", json={"phone": PRIYA}).status_code for _ in range(4)
    ]
    assert statuses == [200, 200, 200, 429]


def test_bad_phone_number_is_a_validation_error(api):
    response = api.post("/api/v1/auth/otp/request", json={"phone": "12345"})
    assert response.json()["code"] == "VALIDATION_FAILED"


def test_order_detail_has_both_parcels_with_their_events(api):
    order = api.get("/api/v1/me/orders/ORD-10023", headers=sign_in(api)).json()

    assert order["totals"]["total_paise"] == 434_800
    delivered, moving = order["shipments"]
    assert (delivered["awb"], delivered["status"]) == ("SX100045", "DELIVERED")
    assert [e["code"] for e in delivered["events"]][-1] == "DELIVERED"
    assert (moving["awb"], moving["status"]) == ("SX100046", "IN_TRANSIT")


def test_another_customers_order_looks_missing(api):
    response = api.get("/api/v1/me/orders/ORD-10023", headers=sign_in(api, RAHUL))
    assert response.status_code == 404


def test_orders_need_a_customer_token(api):
    assert api.get("/api/v1/me/orders").json()["code"] == "UNAUTHORIZED"
    assert api.get("/api/v1/me/orders", headers=admin(api)).json()["code"] == "FORBIDDEN"


def test_admin_login_rejects_a_wrong_password(api):
    body = {"email": "admin@demo.store", "password": "nope"}
    assert api.post("/api/v1/admin/auth/login", json=body).status_code == 401


def test_admin_creates_a_test_order(api):
    body = {"customer_phone": PRIYA, "items": [{"sku": "JEANS-30", "quantity": 1}]}
    order = api.post("/api/v1/admin/orders", json=body, headers=admin(api)).json()

    assert order["order_number"] == "ORD-10027"
    assert order["status"] == "CONFIRMED"
    assert order["totals"]["total_paise"] == 236_000  # 2,000 + 18% tax


def test_admin_list_filters_by_status(api):
    page = api.get("/api/v1/admin/orders?status=DELIVERED", headers=admin(api)).json()
    assert {o["order_number"] for o in page["items"]} == {"ORD-10025", "ORD-10026"}
    assert page["total"] == 2


def test_admin_search_finds_orders_by_phone_or_order_number(api):
    def numbers(search):
        page = api.get("/api/v1/admin/orders", params={"search": search}, headers=admin(api)).json()
        return {o["order_number"] for o in page["items"]}

    assert numbers("98765 43210") == {"ORD-10023", "ORD-10024"}  # Priya, typed with a space
    assert numbers("+91 9988776655") == {"ORD-10026"}  # Ananya, with the country code
    assert numbers("10025") == {"ORD-10025"}  # part of an order number
    assert numbers("0000000000") == set()


def test_customer_order_list_loads_items_in_one_query(api, seeded):
    from sqlalchemy import event

    for _ in range(5):  # 7 orders in all, so a query per order would show
        api.post(
            "/api/v1/admin/orders",
            headers=admin(api),
            json={"customer_phone": PRIYA, "items": [{"sku": "SHIRT-BLU-S", "quantity": 1}]},
        )
    priya = sign_in(api)
    statements = []
    engine = seeded.kw["bind"]
    listener = lambda *args: statements.append(args[2])  # noqa: E731
    event.listen(engine, "before_cursor_execute", listener)
    try:
        orders = api.get("/api/v1/me/orders", headers=priya).json()
    finally:
        event.remove(engine, "before_cursor_execute", listener)
    assert len(orders) == 7 and [o["item_count"] for o in orders][-2:] == [1, 3]
    selects = [s for s in statements if s.lstrip().upper().startswith("SELECT")]
    assert len(selects) <= 3  # orders + their items, however many orders (no N+1)

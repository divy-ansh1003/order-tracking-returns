def test_ping_returns_ok_with_server_time(client):
    response = client.get("/api/v1/ping")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "time": "2026-11-30T04:30:00Z"}


def test_docs_are_served(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").json()["info"]["title"] == "Order Tracking & Returns"

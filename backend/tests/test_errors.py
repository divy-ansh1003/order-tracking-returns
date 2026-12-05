"""Every error must come back in the ApiError format: code, message, timestamp, path."""

import pytest
from pydantic import BaseModel, Field

from app.core.errors import HTTP_STATUS, ApiException, ErrorCode


class QuantityIn(BaseModel):
    quantity: int = Field(ge=1)


@pytest.fixture
def client_with_test_routes(app, client):
    @app.get("/api/v1/test/conflict")
    def conflict():
        raise ApiException(
            ErrorCode.INVALID_TRANSITION, "Cannot move shipment from CREATED to DELIVERED"
        )

    @app.post("/api/v1/test/validate")
    def validate(body: QuantityIn):
        return body

    @app.get("/api/v1/test/boom")
    def boom():
        raise RuntimeError("unexpected")

    return client


def assert_api_error(response, status: int, code: str, path: str):
    assert response.status_code == status
    body = response.json()
    assert set(body) == {"code", "message", "timestamp", "path"}
    assert body["code"] == code
    assert body["path"] == path
    return body


def test_api_exception_uses_its_code_and_status(client_with_test_routes):
    response = client_with_test_routes.get("/api/v1/test/conflict")

    body = assert_api_error(response, 409, "INVALID_TRANSITION", "/api/v1/test/conflict")
    assert body["message"] == "Cannot move shipment from CREATED to DELIVERED"


def test_validation_error_names_the_field(client_with_test_routes):
    response = client_with_test_routes.post("/api/v1/test/validate", json={"quantity": 0})

    body = assert_api_error(response, 400, "VALIDATION_FAILED", "/api/v1/test/validate")
    assert body["message"].startswith("quantity:")


def test_unknown_path_is_not_found(client):
    assert_api_error(client.get("/api/v1/nope"), 404, "NOT_FOUND", "/api/v1/nope")


def test_unexpected_error_hides_details(client_with_test_routes):
    response = client_with_test_routes.get("/api/v1/test/boom")

    body = assert_api_error(response, 500, "INTERNAL_ERROR", "/api/v1/test/boom")
    assert "unexpected" not in body["message"]


@pytest.mark.parametrize(
    ("code", "status"),
    [
        (ErrorCode.NOT_ELIGIBLE, 409),
        (ErrorCode.RATE_LIMITED, 429),
        (ErrorCode.UNAUTHORIZED, 401),
        (ErrorCode.OTP_INVALID, 401),
        (ErrorCode.INVALID_SIGNATURE, 401),
        (ErrorCode.OTP_LOCKED, 423),
        (ErrorCode.OUT_OF_STOCK, 409),
        (ErrorCode.IDEMPOTENCY_CONFLICT, 409),
    ],
)
def test_error_code_status_mapping(code, status):
    assert code.http_status == status


def test_every_error_code_has_a_status():
    assert set(ErrorCode) == set(HTTP_STATUS)

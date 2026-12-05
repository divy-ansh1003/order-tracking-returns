"""One error format for every 4xx and 5xx response (see the HLD's API design section)."""

import logging
from datetime import UTC, datetime
from enum import StrEnum

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger(__name__)


class ErrorCode(StrEnum):
    VALIDATION_FAILED = "VALIDATION_FAILED"
    UNAUTHORIZED = "UNAUTHORIZED"
    OTP_INVALID = "OTP_INVALID"
    INVALID_SIGNATURE = "INVALID_SIGNATURE"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    INVALID_TRANSITION = "INVALID_TRANSITION"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    OUT_OF_STOCK = "OUT_OF_STOCK"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"
    CONCURRENT_UPDATE = "CONCURRENT_UPDATE"
    OTP_LOCKED = "OTP_LOCKED"
    RATE_LIMITED = "RATE_LIMITED"
    INTERNAL_ERROR = "INTERNAL_ERROR"

    @property
    def http_status(self) -> int:
        return HTTP_STATUS[self]


HTTP_STATUS: dict[ErrorCode, int] = {
    ErrorCode.VALIDATION_FAILED: 400,
    ErrorCode.UNAUTHORIZED: 401,
    ErrorCode.OTP_INVALID: 401,
    ErrorCode.INVALID_SIGNATURE: 401,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.INVALID_TRANSITION: 409,
    ErrorCode.NOT_ELIGIBLE: 409,
    ErrorCode.OUT_OF_STOCK: 409,
    ErrorCode.IDEMPOTENCY_CONFLICT: 409,
    ErrorCode.CONCURRENT_UPDATE: 409,
    ErrorCode.OTP_LOCKED: 423,
    ErrorCode.RATE_LIMITED: 429,
    ErrorCode.INTERNAL_ERROR: 500,
}


class ApiError(BaseModel):
    code: ErrorCode
    message: str
    timestamp: datetime
    path: str


class ApiException(Exception):
    """Raise from services for expected business errors, e.g.

    raise ApiException(ErrorCode.NOT_ELIGIBLE, "Return window for Cotton shirt closed on 2 Dec")
    """

    def __init__(self, code: ErrorCode, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _response(code: ErrorCode, message: str, request: Request) -> JSONResponse:
    body = ApiError(code=code, message=message, timestamp=datetime.now(UTC), path=request.url.path)
    return JSONResponse(status_code=code.http_status, content=body.model_dump(mode="json"))


def _code_for_status(status: int) -> ErrorCode:
    for code, code_status in HTTP_STATUS.items():
        if code_status == status:
            return code
    return ErrorCode.INTERNAL_ERROR


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiException)
    async def handle_api(request: Request, exc: ApiException) -> JSONResponse:
        return _response(exc.code, exc.message, request)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        problems = []
        for err in exc.errors():
            field = ".".join(str(part) for part in err["loc"][1:]) or "body"
            problems.append(f"{field}: {err['msg']}")
        return _response(ErrorCode.VALIDATION_FAILED, "; ".join(problems), request)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return _response(ErrorCode.NOT_FOUND, "No endpoint at this path", request)
        return _response(_code_for_status(exc.status_code), str(exc.detail), request)

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        log.exception("Unexpected error on %s", request.url.path)
        return _response(ErrorCode.INTERNAL_ERROR, "Something went wrong", request)

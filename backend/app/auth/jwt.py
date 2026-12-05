"""Customer and admin tokens (HLD "Token design"): HS256 JWTs signed with JWT_SECRET."""

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

import jwt

from app.core.config import get_settings
from app.core.errors import ApiException, ErrorCode


class Role(StrEnum):
    CUSTOMER = "CUSTOMER"
    ADMIN = "ADMIN"


@dataclass(frozen=True)
class TokenOut:
    access_token: str
    expires_in: int  # seconds


def issue_token(subject_id: int, role: Role, now: datetime) -> TokenOut:
    settings = get_settings()
    hours = settings.customer_token_hours if role is Role.CUSTOMER else settings.admin_token_hours
    claims = {
        "sub": str(subject_id),
        "role": role.value,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=hours)).timestamp()),
        "jti": secrets.token_hex(8),
    }
    token = jwt.encode(claims, settings.jwt_secret, algorithm="HS256")
    return TokenOut(access_token=token, expires_in=hours * 3600)


def read_token(token: str, role: Role) -> int:
    """Returns the subject id, or raises 401/403."""
    try:
        claims = jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise ApiException(ErrorCode.UNAUTHORIZED, "Sign in again") from exc
    if claims.get("role") != role.value:
        raise ApiException(ErrorCode.FORBIDDEN, "This token can't open this page")
    return int(claims["sub"])

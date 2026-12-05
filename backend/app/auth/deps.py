"""FastAPI dependencies that read the bearer token. Use them in route signatures."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.jwt import Role, read_token
from app.core.errors import ApiException, ErrorCode

bearer = HTTPBearer(auto_error=False)
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


def _token(credentials: HTTPAuthorizationCredentials | None) -> str:
    if credentials is None:
        raise ApiException(ErrorCode.UNAUTHORIZED, "Sign in first")
    return credentials.credentials


def require_customer(credentials: Credentials) -> int:
    """The signed-in customer's id."""
    return read_token(_token(credentials), Role.CUSTOMER)


def require_admin(credentials: Credentials) -> int:
    """The signed-in admin's id."""
    return read_token(_token(credentials), Role.ADMIN)


CustomerId = Annotated[int, Depends(require_customer)]
AdminId = Annotated[int, Depends(require_admin)]

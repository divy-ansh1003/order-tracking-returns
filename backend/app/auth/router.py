from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import service
from app.core.clock import Now, get_now
from app.core.phone import mask_phone
from app.db.session import get_db

router = APIRouter(tags=["auth"])
Db = Annotated[Session, Depends(get_db)]
Clock = Annotated[Now, Depends(get_now)]


class OtpRequestIn(BaseModel):
    phone: str = Field(examples=["+91 98765 43210"])


class OtpRequestOut(BaseModel):
    phone_masked: str
    expires_in: int
    demo_code: str | None = None


class OtpVerifyIn(BaseModel):
    phone: str = Field(examples=["9876543210"])
    code: str = Field(min_length=6, max_length=6, examples=["482913"])


class CustomerOut(BaseModel):
    id: int
    name: str | None
    phone_masked: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class CustomerTokenOut(TokenOut):
    customer: CustomerOut


class AdminLoginIn(BaseModel):
    email: str = Field(examples=["admin@demo.store"])
    password: str


@router.post("/auth/otp/request", response_model=OtpRequestOut)
def request_otp(body: OtpRequestIn, db: Db, now: Clock) -> OtpRequestOut:
    sent = service.request_otp(db, body.phone, now())
    return OtpRequestOut(
        phone_masked=mask_phone(sent.phone), expires_in=sent.expires_in, demo_code=sent.demo_code
    )


@router.post("/auth/otp/verify", response_model=CustomerTokenOut)
def verify_otp(body: OtpVerifyIn, db: Db, now: Clock) -> CustomerTokenOut:
    token, customer = service.verify_otp(db, body.phone, body.code, now())
    return CustomerTokenOut(
        access_token=token.access_token,
        expires_in=token.expires_in,
        customer=CustomerOut(
            id=customer.id, name=customer.name, phone_masked=mask_phone(customer.phone)
        ),
    )


@router.post("/admin/auth/login", response_model=TokenOut)
def admin_login(body: AdminLoginIn, db: Db, now: Clock) -> TokenOut:
    token = service.admin_login(db, body.email, body.password, now())
    return TokenOut(access_token=token.access_token, expires_in=token.expires_in)

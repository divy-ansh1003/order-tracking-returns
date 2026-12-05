"""Phone OTP sign-in and admin password sign-in (HLD "OTP sign-in")."""

import logging
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

import bcrypt
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.jwt import Role, TokenOut, issue_token
from app.auth.models import AdminUser, OtpChallenge
from app.core.config import get_settings
from app.core.errors import ApiException, ErrorCode
from app.core.phone import normalize_phone
from app.customers.models import Customer

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class OtpSent:
    phone: str
    expires_in: int
    demo_code: str | None  # only when DEMO_MODE=true, because no real SMS is sent


def _hash(secret: str) -> str:
    return bcrypt.hashpw(secret.encode(), bcrypt.gensalt(rounds=8)).decode()


def _matches(secret: str, hashed: str) -> bool:
    return bcrypt.checkpw(secret.encode(), hashed.encode())


def request_otp(db: Session, raw_phone: str, now: datetime) -> OtpSent:
    settings = get_settings()
    phone = normalize_phone(raw_phone)

    window_start = now - timedelta(minutes=settings.otp_request_window_minutes)
    recent = db.scalar(
        select(func.count())
        .select_from(OtpChallenge)
        .where(OtpChallenge.phone == phone, OtpChallenge.created_at > window_start)
    )
    if recent >= settings.otp_max_requests:
        raise ApiException(ErrorCode.RATE_LIMITED, "Too many codes requested. Try again later.")

    code = f"{secrets.randbelow(1_000_000):06d}"
    db.add(
        OtpChallenge(
            phone=phone,
            code_hash=_hash(code),
            expires_at=now + timedelta(minutes=settings.otp_ttl_minutes),
            created_at=now,
        )
    )
    db.commit()
    # A real system hands the code to an SMS provider here. We log it instead.
    log.info("OTP for %s: %s", phone[-4:], code if settings.demo_mode else "******")
    return OtpSent(
        phone=phone,
        expires_in=settings.otp_ttl_minutes * 60,
        demo_code=code if settings.demo_mode else None,
    )


def verify_otp(db: Session, raw_phone: str, code: str, now: datetime) -> tuple[TokenOut, Customer]:
    settings = get_settings()
    phone = normalize_phone(raw_phone)
    challenge = db.scalar(
        select(OtpChallenge)
        .where(OtpChallenge.phone == phone, OtpChallenge.consumed_at.is_(None))
        .order_by(OtpChallenge.created_at.desc())
        .limit(1)
        .with_for_update()
    )
    if challenge is None or challenge.expires_at <= now:
        raise ApiException(ErrorCode.OTP_INVALID, "The code has expired. Request a new one.")
    if challenge.attempts >= settings.otp_max_attempts:
        raise ApiException(ErrorCode.OTP_LOCKED, "Too many wrong codes. Request a new one.")
    if not _matches(code.strip(), challenge.code_hash):
        challenge.attempts += 1
        db.commit()
        if challenge.attempts >= settings.otp_max_attempts:
            raise ApiException(ErrorCode.OTP_LOCKED, "Too many wrong codes. Request a new one.")
        raise ApiException(ErrorCode.OTP_INVALID, "That code is not right. Check and try again.")

    challenge.consumed_at = now
    customer = db.scalar(select(Customer).where(Customer.phone == phone))
    if customer is None:  # first sign-in creates the account
        customer = Customer(phone=phone)
        db.add(customer)
        db.flush()
    db.commit()
    return issue_token(customer.id, Role.CUSTOMER, now), customer


def admin_login(db: Session, email: str, password: str, now: datetime) -> TokenOut:
    admin = db.scalar(select(AdminUser).where(AdminUser.email == email.strip().lower()))
    if admin is None or not _matches(password, admin.password_hash):
        raise ApiException(ErrorCode.UNAUTHORIZED, "Wrong email or password")
    return issue_token(admin.id, Role.ADMIN, now)

"""App settings, read from environment variables (or a .env file)."""

import secrets
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Order Tracking & Returns"
    database_url: str = "postgresql+psycopg://ordertrack:ordertrack@localhost:5432/ordertrack"
    cors_allowed_origins: list[str] = ["http://localhost:5173"]

    # Demo mode: the OTP is returned by the API and shown on the login screen,
    # because there is no real SMS provider. Never turn this on with real customers.
    demo_mode: bool = False

    # Secrets come only from the environment (backend/.env locally), never from code.
    # Left empty, the app makes a random one at start-up (see secret_or_random below),
    # which is fine for local development: tokens just stop working after a restart.
    jwt_secret: str = ""
    customer_token_hours: int = 24
    admin_token_hours: int = 8

    # Phone OTP login
    otp_ttl_minutes: int = 5
    otp_max_attempts: int = 5
    otp_max_requests: int = 3  # per phone ...
    otp_request_window_minutes: int = 10  # ... in this many minutes

    # Courier webhook (HMAC-SHA256 over the raw body)
    courier_webhook_secret: str = ""
    courier_event_max_age_minutes: int = 5
    max_delivery_attempts: int = 3

    # Demo admin created by scripts/seed.py (empty = a random password, printed by the seed)
    demo_admin_password: str = ""

    # Refunds and notifications
    refund_max_retries: int = 3
    # Share of fake-gateway refund calls that fail (0.0 = never, 0.3 = 30%), to demo retries.
    gateway_failure_rate: float = 0.0
    outbox_poll_seconds: int = 2

    # Business rules from the PRD (config, not hard-coded)
    return_window_days: int = 7
    return_zone: str = "Asia/Kolkata"
    customer_fault_fee_paise: int = 5000
    tax_rate_percent: int = 18


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.jwt_secret = secret_or_random(settings.jwt_secret)
    settings.courier_webhook_secret = secret_or_random(settings.courier_webhook_secret)
    return settings


def secret_or_random(value: str) -> str:
    """Use the configured secret, or a random one for this run if none is set."""
    return value or secrets.token_urlsafe(48)

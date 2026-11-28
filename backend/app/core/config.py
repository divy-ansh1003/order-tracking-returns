"""App settings, read from environment variables (or a .env file)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Order Tracking & Returns"
    database_url: str = "postgresql+psycopg://ordertrack:ordertrack@localhost:5432/ordertrack"
    cors_allowed_origins: list[str] = ["http://localhost:5173"]

    # Business rules from the PRD (config, not hard-coded)
    return_window_days: int = 7
    return_zone: str = "Asia/Kolkata"
    customer_fault_fee_paise: int = 5000
    tax_rate_percent: int = 18


@lru_cache
def get_settings() -> Settings:
    return Settings()

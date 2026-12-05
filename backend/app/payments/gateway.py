"""A pretend payment gateway (think Razorpay refunds) so retries can be shown and tested.

Like a real gateway it is idempotent: the same idempotency key never pays twice, it just
returns the first result again. Set GATEWAY_FAILURE_RATE to make some calls fail.
"""

import random
import secrets
from dataclasses import dataclass

from app.core.config import get_settings


@dataclass(frozen=True)
class GatewayResult:
    success: bool
    reference: str | None = None
    error: str | None = None


class FakeGateway:
    def __init__(self) -> None:
        self.paid: dict[str, str] = {}  # idempotency key -> gateway reference
        self.calls = 0

    def refund(self, idempotency_key: str, amount_paise: int, payment_ref: str | None):
        self.calls += 1
        if idempotency_key in self.paid:  # already paid: same answer, no second payment
            return GatewayResult(success=True, reference=self.paid[idempotency_key])
        if random.random() < get_settings().gateway_failure_rate:
            return GatewayResult(success=False, error="Gateway timeout")
        reference = f"rfnd_sim_{secrets.token_hex(6)}"
        self.paid[idempotency_key] = reference
        return GatewayResult(success=True, reference=reference)


gateway = FakeGateway()  # one per process; tests replace it

"""Refund status. A FAILED refund goes back to INITIATED when an admin retries it."""

from enum import StrEnum


class RefundMethod(StrEnum):
    ORIGINAL = "ORIGINAL"  # back to the card or UPI used to pay
    STORE_CREDIT = "STORE_CREDIT"  # the only option for COD orders


class RefundStatus(StrEnum):
    INITIATED = "INITIATED"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"

    def allowed_next(self) -> frozenset["RefundStatus"]:
        return ALLOWED_NEXT.get(self, frozenset())

    def can_transition_to(self, target: "RefundStatus") -> bool:
        return target in self.allowed_next()


ALLOWED_NEXT: dict[RefundStatus, frozenset[RefundStatus]] = {
    RefundStatus.INITIATED: frozenset({RefundStatus.SUCCESS, RefundStatus.FAILED}),
    RefundStatus.FAILED: frozenset({RefundStatus.INITIATED}),
    # SUCCESS is final.
}

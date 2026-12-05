"""Return and exchange status. See "State machines" in Design v2.

RETURN:   REQUESTED -> APPROVED -> PICKED_UP -> RECEIVED -> REFUND_INITIATED -> REFUNDED
EXCHANGE: REQUESTED -> APPROVED -> PICKED_UP -> RECEIVED -> REPLACEMENT_SHIPPED -> COMPLETED
An exchange whose new size has sold out by RECEIVED becomes a refund (RECEIVED -> REFUND_INITIATED).
"""

from enum import StrEnum


class ReturnType(StrEnum):
    RETURN = "RETURN"
    EXCHANGE = "EXCHANGE"


class ReturnStatus(StrEnum):
    REQUESTED = "REQUESTED"
    APPROVED = "APPROVED"
    PICKED_UP = "PICKED_UP"
    RECEIVED = "RECEIVED"
    REFUND_INITIATED = "REFUND_INITIATED"
    REFUNDED = "REFUNDED"
    REPLACEMENT_SHIPPED = "REPLACEMENT_SHIPPED"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"

    def allowed_next(self) -> frozenset["ReturnStatus"]:
        return ALLOWED_NEXT.get(self, frozenset())

    def can_transition_to(self, target: "ReturnStatus") -> bool:
        return target in self.allowed_next()


ALLOWED_NEXT: dict[ReturnStatus, frozenset[ReturnStatus]] = {
    ReturnStatus.REQUESTED: frozenset({ReturnStatus.APPROVED, ReturnStatus.REJECTED}),
    ReturnStatus.APPROVED: frozenset({ReturnStatus.PICKED_UP, ReturnStatus.CANCELLED}),
    ReturnStatus.PICKED_UP: frozenset({ReturnStatus.RECEIVED}),
    ReturnStatus.RECEIVED: frozenset(
        {ReturnStatus.REFUND_INITIATED, ReturnStatus.REPLACEMENT_SHIPPED, ReturnStatus.REJECTED}
    ),
    ReturnStatus.REFUND_INITIATED: frozenset({ReturnStatus.REFUNDED}),
    ReturnStatus.REPLACEMENT_SHIPPED: frozenset({ReturnStatus.COMPLETED}),
    # REFUNDED, COMPLETED, REJECTED and CANCELLED are final.
}

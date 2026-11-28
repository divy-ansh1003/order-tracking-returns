"""Return lifecycle. See the PRD "Status flows" diagram.

TODO (B-10..B-14): fill in ALLOWED_NEXT:
    REQUESTED -> APPROVED | REJECTED | CANCELLED
    APPROVED -> PICKED_UP | CANCELLED
    PICKED_UP -> RECEIVED
    RECEIVED -> REFUNDED | REJECTED
"""

from enum import StrEnum


class ReturnStatus(StrEnum):
    REQUESTED = "REQUESTED"
    APPROVED = "APPROVED"
    PICKED_UP = "PICKED_UP"
    RECEIVED = "RECEIVED"
    REFUNDED = "REFUNDED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"

    def allowed_next(self) -> frozenset["ReturnStatus"]:
        return ALLOWED_NEXT.get(self, frozenset())

    def can_transition_to(self, target: "ReturnStatus") -> bool:
        return target in self.allowed_next()


ALLOWED_NEXT: dict[ReturnStatus, frozenset[ReturnStatus]] = {
    # TODO
}

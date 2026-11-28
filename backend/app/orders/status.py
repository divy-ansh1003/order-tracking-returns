"""Order lifecycle. See the PRD "Status flows" diagram.

TODO (B-05): fill in ALLOWED_NEXT and add unit tests:
    PLACED -> CONFIRMED | CANCELLED
    CONFIRMED -> SHIPPED | CANCELLED
    SHIPPED -> OUT_FOR_DELIVERY
    OUT_FOR_DELIVERY -> DELIVERED
"""

from enum import StrEnum


class OrderStatus(StrEnum):
    PLACED = "PLACED"
    CONFIRMED = "CONFIRMED"
    SHIPPED = "SHIPPED"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"

    def allowed_next(self) -> frozenset["OrderStatus"]:
        return ALLOWED_NEXT.get(self, frozenset())

    def can_transition_to(self, target: "OrderStatus") -> bool:
        return target in self.allowed_next()


ALLOWED_NEXT: dict[OrderStatus, frozenset[OrderStatus]] = {
    # TODO (B-05)
}

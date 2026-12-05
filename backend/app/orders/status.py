"""Order status. See "State machines" in Design v2 and "Order status rollup" in the HLD.

The order status is never set by hand: orders.rollup (B-09) works it out from the
order's forward shipments after every shipment change. ALLOWED_NEXT lists the moves
that rollup (and cancellation) may make.
"""

from enum import StrEnum


class OrderStatus(StrEnum):
    CONFIRMED = "CONFIRMED"
    PARTIALLY_SHIPPED = "PARTIALLY_SHIPPED"
    SHIPPED = "SHIPPED"
    PARTIALLY_DELIVERED = "PARTIALLY_DELIVERED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"

    def allowed_next(self) -> frozenset["OrderStatus"]:
        return ALLOWED_NEXT.get(self, frozenset())

    def can_transition_to(self, target: "OrderStatus") -> bool:
        return target in self.allowed_next()


ALLOWED_NEXT: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.CONFIRMED: frozenset(
        {OrderStatus.PARTIALLY_SHIPPED, OrderStatus.SHIPPED, OrderStatus.CANCELLED}
    ),
    OrderStatus.PARTIALLY_SHIPPED: frozenset(
        {OrderStatus.SHIPPED, OrderStatus.PARTIALLY_DELIVERED}
    ),
    OrderStatus.SHIPPED: frozenset({OrderStatus.PARTIALLY_DELIVERED, OrderStatus.DELIVERED}),
    OrderStatus.PARTIALLY_DELIVERED: frozenset({OrderStatus.DELIVERED}),
    # DELIVERED and CANCELLED are final.
}

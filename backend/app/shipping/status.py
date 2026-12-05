"""Shipment status, shared by deliveries, return pickups and exchange replacements.

CREATED -> PICKED_UP -> IN_TRANSIT -> OUT_FOR_DELIVERY -> DELIVERED
OUT_FOR_DELIVERY -> DELIVERY_FAILED -> OUT_FOR_DELIVERY (next attempt)
                                    -> RTO_IN_TRANSIT -> RTO_DELIVERED (after the last attempt)
The attempt limit (settings.max_delivery_attempts) is checked in the service, not here.
"""

from enum import StrEnum


class ShipmentPurpose(StrEnum):
    ORDER = "ORDER"
    RETURN_PICKUP = "RETURN_PICKUP"
    REPLACEMENT = "REPLACEMENT"


class ShipmentStatus(StrEnum):
    CREATED = "CREATED"
    PICKED_UP = "PICKED_UP"
    IN_TRANSIT = "IN_TRANSIT"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    DELIVERY_FAILED = "DELIVERY_FAILED"
    RTO_IN_TRANSIT = "RTO_IN_TRANSIT"
    RTO_DELIVERED = "RTO_DELIVERED"

    def allowed_next(self) -> frozenset["ShipmentStatus"]:
        return ALLOWED_NEXT.get(self, frozenset())

    def can_transition_to(self, target: "ShipmentStatus") -> bool:
        return target in self.allowed_next()


ALLOWED_NEXT: dict[ShipmentStatus, frozenset[ShipmentStatus]] = {
    ShipmentStatus.CREATED: frozenset({ShipmentStatus.PICKED_UP}),
    ShipmentStatus.PICKED_UP: frozenset({ShipmentStatus.IN_TRANSIT}),
    ShipmentStatus.IN_TRANSIT: frozenset({ShipmentStatus.OUT_FOR_DELIVERY}),
    ShipmentStatus.OUT_FOR_DELIVERY: frozenset(
        {ShipmentStatus.DELIVERED, ShipmentStatus.DELIVERY_FAILED}
    ),
    ShipmentStatus.DELIVERY_FAILED: frozenset(
        {ShipmentStatus.OUT_FOR_DELIVERY, ShipmentStatus.RTO_IN_TRANSIT}
    ),
    ShipmentStatus.RTO_IN_TRANSIT: frozenset({ShipmentStatus.RTO_DELIVERED}),
    # DELIVERED and RTO_DELIVERED are final.
}

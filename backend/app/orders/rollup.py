"""Order status worked out from its delivery shipments (HLD "Order status rollup").

The order status is never edited by hand: call recalculate() after any shipment change.
"""

from sqlalchemy.orm import Session

from app.audit.models import ActorType, EntityType
from app.audit.service import record
from app.orders.models import CustomerOrder
from app.orders.status import OrderStatus
from app.shipping.status import ShipmentPurpose, ShipmentStatus

NOT_YET_PICKED_UP = {ShipmentStatus.CREATED}


def rolled_up_status(ordered: int, picked_up: int, delivered: int) -> OrderStatus:
    """Pure rule, easy to test. Counts are item quantities."""
    if ordered and delivered >= ordered:
        return OrderStatus.DELIVERED
    if delivered > 0:
        return OrderStatus.PARTIALLY_DELIVERED
    if ordered and picked_up >= ordered:
        return OrderStatus.SHIPPED
    if picked_up > 0:
        return OrderStatus.PARTIALLY_SHIPPED
    return OrderStatus.CONFIRMED


def recalculate(db: Session, order: CustomerOrder) -> None:
    if order.status == OrderStatus.CANCELLED:
        return
    ordered = sum(item.quantity for item in order.items)
    picked_up = delivered = 0
    for shipment in order.shipments:
        if shipment.purpose != ShipmentPurpose.ORDER:
            continue
        quantity = sum(line.quantity for line in shipment.items)
        if shipment.status not in NOT_YET_PICKED_UP:
            picked_up += quantity
        if shipment.status == ShipmentStatus.DELIVERED:
            delivered += quantity

    new_status = rolled_up_status(ordered, picked_up, delivered)
    if new_status != order.status:
        record(db, EntityType.ORDER, order.id, order.status, new_status, ActorType.SYSTEM)
        order.status = new_status

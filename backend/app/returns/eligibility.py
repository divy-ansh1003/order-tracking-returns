"""Which items of an order can be returned, and how many (PRD "Return eligibility").

Decided per item, because items of one order can arrive on different days:
  1. its parcel was delivered,
  2. today is within the product's window (7 days) of that delivery, until 23:59 IST,
  3. the product is returnable,
  4. the quantity is not already in an active or completed return.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.core.config import get_settings
from app.orders.models import CustomerOrder, OrderItem
from app.returns.status import ReturnStatus
from app.shipping.status import ShipmentPurpose, ShipmentStatus

NOT_COUNTED = {ReturnStatus.REJECTED, ReturnStatus.CANCELLED}  # these free the quantity again


@dataclass(frozen=True)
class ItemEligibility:
    order_item_id: int
    returnable_quantity: int
    return_by: date | None
    reason_unavailable: str | None  # shown to the customer when nothing can be returned


def deadline(delivered_at: datetime, window_days: int, zone: ZoneInfo) -> datetime:
    """The last moment a return is allowed: 23:59:59 on day N after delivery, local time."""
    last_day = delivered_at.astimezone(zone).date() + timedelta(days=window_days)
    return datetime.combine(last_day, time(23, 59, 59), tzinfo=zone)


def check_order(order: CustomerOrder, now: datetime) -> dict[int, ItemEligibility]:
    zone = ZoneInfo(get_settings().return_zone)
    delivered_qty: dict[int, int] = {}
    delivered_at: dict[int, datetime] = {}
    for shipment in order.shipments:
        if shipment.purpose != ShipmentPurpose.ORDER or shipment.status != ShipmentStatus.DELIVERED:
            continue
        for line in shipment.items:
            delivered_qty[line.order_item_id] = (
                delivered_qty.get(line.order_item_id, 0) + line.quantity
            )
            latest = delivered_at.get(line.order_item_id)
            if latest is None or shipment.delivered_at > latest:
                delivered_at[line.order_item_id] = shipment.delivered_at

    in_returns: dict[int, int] = {}
    for ret in order.returns:
        if ret.status in NOT_COUNTED:
            continue
        for line in ret.items:
            in_returns[line.order_item_id] = in_returns.get(line.order_item_id, 0) + line.quantity

    return {
        item.id: check_item(item, delivered_qty, delivered_at, in_returns, now, zone)
        for item in order.items
    }


def check_item(
    item: OrderItem,
    delivered_qty: dict[int, int],
    delivered_at: dict[int, datetime],
    in_returns: dict[int, int],
    now: datetime,
    zone: ZoneInfo,
) -> ItemEligibility:
    product = item.variant.product
    if not product.returnable:
        return ItemEligibility(item.id, 0, None, "This item can't be returned")
    if item.id not in delivered_at:
        return ItemEligibility(item.id, 0, None, "Not delivered yet")

    last_moment = deadline(delivered_at[item.id], product.return_window_days, zone)
    return_by = last_moment.date()
    if now > last_moment:
        return ItemEligibility(
            item.id, 0, return_by, f"Return window closed on {return_by.day} {return_by:%b}"
        )
    left = delivered_qty[item.id] - in_returns.get(item.id, 0)
    if left <= 0:
        return ItemEligibility(item.id, 0, return_by, "Already returned")
    return ItemEligibility(item.id, left, return_by, None)

"""Message text for each notification template. The payload fills in the blanks."""

from typing import Any

TEMPLATES: dict[str, str] = {
    "SHIPMENT_PICKED_UP": "Your order {order_number} has shipped. Track it with {awb}.",
    "SHIPMENT_OUT_FOR_DELIVERY": "Out for delivery today: parcel {awb} of order {order_number}.",
    "SHIPMENT_DELIVERED": "Delivered: parcel {awb} of order {order_number}.",
    "SHIPMENT_DELIVERY_FAILED": (
        "We couldn't deliver parcel {awb} today ({reason}). "
        "We'll try again on the next working day."
    ),
    "SHIPMENT_RETURNING": "Parcel {awb} is going back to the seller after {attempts} failed tries.",
    "RETURN_APPROVED": (
        "Return {rma_number} approved. A courier will pick it up; pickup tracking {awb}."
    ),
    "RETURN_PICKED_UP": "We've picked up return {rma_number}.",
    "RETURN_RECEIVED": "Return {rma_number} reached our warehouse. Your refund is on its way.",
    "RETURN_REJECTED": "Return {rma_number} was not accepted: {reason}.",
    "REFUND_ISSUED": "Refund of Rs {amount} for {rma_number} sent to your {method}.",
}


def render(template: str, payload: dict[str, Any]) -> str:
    """The text of one message. Unknown templates or missing fields never crash the inbox."""
    text = TEMPLATES.get(template)
    if text is None:
        return template
    try:
        return text.format(**payload)
    except (KeyError, IndexError):
        return text

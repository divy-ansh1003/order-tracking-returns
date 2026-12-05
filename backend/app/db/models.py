"""Imports every model module so SQLAlchemy and Alembic see all 18 tables.

Import this module (not the individual ones) wherever all tables must be known.
"""

from app.audit.models import StatusHistory
from app.auth.models import AdminUser, OtpChallenge
from app.catalog.models import Product, ProductVariant
from app.core.models import IdempotencyRecord
from app.customers.models import Customer, StoreCreditEntry
from app.notifications.models import Notification
from app.orders.models import CustomerOrder, OrderItem, Payment
from app.payments.models import Refund
from app.returns.models import ReturnItem, ReturnRequest
from app.shipping.models import Shipment, ShipmentItem, TrackingEvent

__all__ = [
    "AdminUser",
    "Customer",
    "CustomerOrder",
    "IdempotencyRecord",
    "Notification",
    "OrderItem",
    "OtpChallenge",
    "Payment",
    "Product",
    "ProductVariant",
    "Refund",
    "ReturnItem",
    "ReturnRequest",
    "Shipment",
    "ShipmentItem",
    "StatusHistory",
    "StoreCreditEntry",
    "TrackingEvent",
]

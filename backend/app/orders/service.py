"""Orders: creation (stands in for checkout), customer and admin views."""

from datetime import datetime
from fractions import Fraction

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.audit.models import ActorType, EntityType
from app.audit.service import record
from app.catalog.models import ProductVariant
from app.core.config import get_settings
from app.core.errors import ApiException, ErrorCode
from app.core.phone import mask_phone, normalize_phone
from app.customers.models import Customer
from app.orders.models import CustomerOrder, OrderItem, Payment, PaymentMethod, PaymentStatus
from app.orders.schemas import (
    AdminOrderDetailOut,
    OrderDetailOut,
    OrderItemOut,
    OrderSummaryOut,
    TotalsOut,
)
from app.orders.status import OrderStatus
from app.refund.calculator import round_half_up
from app.returns.schemas import ReturnSummaryOut
from app.shipping.service import packed_quantities, shipment_out
from app.shipping.status import ShipmentPurpose

DEFAULT_ADDRESS = {"line1": "Flat 12, Lake View Apartments", "city": "Pune", "pincode": "411001"}


def next_order_number(db: Session) -> str:
    last = db.scalar(select(func.max(CustomerOrder.order_number)))
    number = int(last.split("-")[1]) + 1 if last else 10001
    return f"ORD-{number}"


def create_order(
    db: Session,
    customer: Customer,
    method: PaymentMethod,
    lines: list[tuple[ProductVariant, int]],
    placed_at: datetime,
    discount: int = 0,
    shipping: int = 0,
    order_number: str | None = None,
) -> CustomerOrder:
    subtotal = sum(variant.price_paise * qty for variant, qty in lines)
    if discount > subtotal:
        raise ApiException(ErrorCode.VALIDATION_FAILED, "discount: more than the subtotal")
    tax_rate = Fraction(get_settings().tax_rate_percent, 100)
    tax = round_half_up(tax_rate * (subtotal - discount))
    total = subtotal - discount + tax + shipping
    order = CustomerOrder(
        order_number=order_number or next_order_number(db),
        customer=customer,
        status=OrderStatus.CONFIRMED,
        payment_method=method,
        subtotal_paise=subtotal,
        discount_paise=discount,
        tax_paise=tax,
        shipping_paise=shipping,
        total_paise=total,
        shipping_address={"name": customer.name, **DEFAULT_ADDRESS},
        placed_at=placed_at,
    )
    for variant, qty in lines:
        order.items.append(
            OrderItem(variant=variant, quantity=qty, unit_price_paise=variant.price_paise)
        )
    paid = method != PaymentMethod.COD
    order.payment = Payment(
        method=method,
        amount_paise=total,
        gateway_ref=f"pay_sim_{order.order_number[-5:]}" if paid else None,
        status=PaymentStatus.PAID if paid else PaymentStatus.COD_PENDING,
    )
    db.add(order)
    db.flush()
    record(
        db,
        EntityType.ORDER,
        order.id,
        None,
        OrderStatus.CONFIRMED,
        ActorType.SYSTEM,
        note="Order placed",
    )
    return order


def create_test_order(db: Session, body, now: datetime) -> CustomerOrder:
    phone = normalize_phone(body.customer_phone)
    customer = db.scalar(select(Customer).where(Customer.phone == phone))
    if customer is None:
        customer = Customer(phone=phone, name=body.customer_name)
        db.add(customer)
    lines = []
    for line in body.items:
        variant = db.scalar(select(ProductVariant).where(ProductVariant.sku == line.sku))
        if variant is None:
            raise ApiException(ErrorCode.VALIDATION_FAILED, f"items: unknown SKU {line.sku}")
        lines.append((variant, line.quantity))
    order = create_order(
        db, customer, body.payment_method, lines, now, body.discount_paise, body.shipping_paise
    )
    db.commit()
    return order


# ---- reading -----------------------------------------------------------------------------


def customer_orders(db: Session, customer_id: int) -> list[OrderSummaryOut]:
    orders = db.scalars(
        select(CustomerOrder)
        .where(CustomerOrder.customer_id == customer_id)
        .order_by(CustomerOrder.placed_at.desc())
        .options(selectinload(CustomerOrder.items))  # one query for all items, not one per order
    )
    return [summary(order) for order in orders]


def customer_order(
    db: Session, customer_id: int, order_number: str, lock: bool = False
) -> CustomerOrder:
    """Another customer's order looks exactly like a missing one, so numbers can't be probed."""
    order = find_order(db, order_number, lock)
    if order.customer_id != customer_id:
        raise ApiException(ErrorCode.NOT_FOUND, f"No order {order_number}")
    return order


def find_order(db: Session, order_number: str, lock: bool = False) -> CustomerOrder:
    query = select(CustomerOrder).where(CustomerOrder.order_number == order_number)
    if lock:
        query = query.with_for_update()
    order = db.scalar(query)
    if order is None:
        raise ApiException(ErrorCode.NOT_FOUND, f"No order {order_number}")
    return order


def summary(order: CustomerOrder) -> OrderSummaryOut:
    return OrderSummaryOut(
        order_number=order.order_number,
        status=order.status,
        placed_at=order.placed_at,
        payment_method=order.payment_method,
        total_paise=order.total_paise,
        item_count=sum(item.quantity for item in order.items),
    )


def detail(order: CustomerOrder) -> OrderDetailOut:
    packed = packed_quantities(order)
    return OrderDetailOut(
        order_number=order.order_number,
        status=order.status,
        placed_at=order.placed_at,
        payment_method=order.payment_method,
        totals=TotalsOut(
            subtotal_paise=order.subtotal_paise,
            discount_paise=order.discount_paise,
            tax_paise=order.tax_paise,
            shipping_paise=order.shipping_paise,
            total_paise=order.total_paise,
        ),
        items=[
            OrderItemOut(
                order_item_id=item.id,
                product_name=item.variant.product.name,
                variant=item.variant.label,
                sku=item.variant.sku,
                quantity=item.quantity,
                unit_price_paise=item.unit_price_paise,
                returnable=item.variant.product.returnable,
                packed_quantity=packed.get(item.id, 0),
            )
            for item in order.items
        ],
        shipments=[shipment_out(s) for s in order.shipments if s.purpose == ShipmentPurpose.ORDER],
        returns=[
            ReturnSummaryOut(
                rma_number=r.rma_number,
                order_number=order.order_number,
                status=r.status,
                estimated_refund_paise=r.estimated_refund_paise,
                created_at=r.created_at,
            )
            for r in order.returns
        ],
    )


def admin_detail(order: CustomerOrder) -> AdminOrderDetailOut:
    return AdminOrderDetailOut(
        **detail(order).model_dump(),
        customer_name=order.customer.name,
        customer_phone_masked=mask_phone(order.customer.phone),
        city=order.shipping_address.get("city"),
    )


def admin_list(
    db: Session, status: str | None, search: str | None, page: int, page_size: int
) -> tuple[list[OrderSummaryOut], int]:
    query = select(CustomerOrder).join(Customer, Customer.id == CustomerOrder.customer_id)
    if status:
        query = query.where(CustomerOrder.status == status)
    if search:
        text_match = CustomerOrder.order_number.ilike(f"%{search.strip()}%")
        digits = "".join(ch for ch in search if ch.isdigit())
        # "98765 43210", "+91 9876543210" or the last digits all find Priya's orders.
        phone_match = Customer.phone.like(f"%{digits[-10:]}%") if len(digits) >= 4 else None
        query = query.where(text_match if phone_match is None else or_(text_match, phone_match))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(
        query.order_by(CustomerOrder.placed_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .options(selectinload(CustomerOrder.items))
    )
    return [summary(order) for order in rows], total

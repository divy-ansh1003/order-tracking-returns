"""Demo data: Priya's week and a few other customers.

    uv run python -m scripts.seed          # add demo data to an empty database
    uv run python -m scripts.seed --reset  # wipe every table first (use before each demo run)

Dates are relative to "now", so the demo always shows the same situation:
  ORD-10023  Priya, UPI  - shirts delivered yesterday, jeans still in transit
  ORD-10024  Priya, COD  - kurta confirmed, not packed yet (to demo packing a shipment)
  ORD-10025  Rahul, card - jeans delivered 10 days ago (return window closed)
  ORD-10026  Ananya, UPI - shirt + innerwear delivered 2 days ago (innerwear not returnable)
Demo logins: customers by phone (OTP shown in demo mode); admin@demo.store with the password
from DEMO_ADMIN_PASSWORD in backend/.env, or a random one that this script prints.
"""

import argparse
import secrets
from datetime import datetime, timedelta
from fractions import Fraction

import bcrypt
from sqlalchemy import select, text
from sqlalchemy.orm import Session

import app.db.models  # noqa: F401  (registers every table)
from app.audit.models import ActorType, EntityType
from app.audit.service import record
from app.auth.models import AdminUser
from app.catalog.models import Product, ProductVariant
from app.core.clock import utc_now
from app.core.config import get_settings
from app.customers.models import Customer
from app.db.session import Base, SessionLocal
from app.orders.models import CustomerOrder, OrderItem, Payment, PaymentMethod, PaymentStatus
from app.orders.status import OrderStatus
from app.refund.calculator import round_half_up
from app.shipping.models import Shipment, ShipmentItem, TrackingEvent
from app.shipping.status import ShipmentPurpose, ShipmentStatus

ADMIN_EMAIL = "admin@demo.store"


def reset(db: Session) -> None:
    names = ", ".join(table.name for table in Base.metadata.sorted_tables)
    db.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))


def add_catalog(db: Session) -> dict[str, ProductVariant]:
    shirt = Product(name="Cotton shirt", returnable=True)
    jeans = Product(name="Slim jeans", returnable=True)
    kurta = Product(name="Cotton kurta", returnable=True)
    innerwear = Product(name="Innerwear pack", returnable=False)
    variants = {
        "SHIRT-BLU-S": ProductVariant(
            product=shirt, size="S", colour="Blue", price_paise=100_000, stock_qty=8
        ),
        "SHIRT-BLU-M": ProductVariant(
            product=shirt, size="M", colour="Blue", price_paise=100_000, stock_qty=5
        ),
        "SHIRT-BLU-L": ProductVariant(
            product=shirt, size="L", colour="Blue", price_paise=100_000, stock_qty=0
        ),
        "JEANS-30": ProductVariant(product=jeans, size="30", price_paise=200_000, stock_qty=6),
        "JEANS-32": ProductVariant(product=jeans, size="32", price_paise=200_000, stock_qty=4),
        "JEANS-34": ProductVariant(product=jeans, size="34", price_paise=200_000, stock_qty=3),
        "KURTA-M": ProductVariant(
            product=kurta, size="M", colour="White", price_paise=150_000, stock_qty=7
        ),
        "INNER-M": ProductVariant(product=innerwear, size="M", price_paise=50_000, stock_qty=20),
    }
    for sku, variant in variants.items():
        variant.sku = sku
        db.add(variant)
    return variants


def add_order(
    db: Session,
    number: str,
    customer: Customer,
    method: PaymentMethod,
    lines: list[tuple[ProductVariant, int]],
    placed_at: datetime,
    discount: int = 0,
    shipping: int = 0,
) -> CustomerOrder:
    subtotal = sum(variant.price_paise * qty for variant, qty in lines)
    tax = round_half_up(Fraction(get_settings().tax_rate_percent, 100) * (subtotal - discount))
    total = subtotal - discount + tax + shipping
    order = CustomerOrder(
        order_number=number,
        customer=customer,
        status=OrderStatus.CONFIRMED,
        payment_method=method,
        subtotal_paise=subtotal,
        discount_paise=discount,
        tax_paise=tax,
        shipping_paise=shipping,
        total_paise=total,
        shipping_address={
            "name": customer.name,
            "line1": "Flat 12, Lake View Apartments",
            "city": "Pune",
            "pincode": "411001",
        },
        placed_at=placed_at,
    )
    for variant, qty in lines:
        order.items.append(
            OrderItem(variant=variant, quantity=qty, unit_price_paise=variant.price_paise)
        )
    paid = method is not PaymentMethod.COD
    order.payment = Payment(
        method=method,
        amount_paise=total,
        gateway_ref=f"pay_sim_{number[-5:]}" if paid else None,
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


def add_shipment(
    db: Session,
    order: CustomerOrder,
    awb: str,
    items: list[OrderItem],
    events: list[tuple[ShipmentStatus, str, datetime]],
    promised: datetime,
) -> Shipment:
    shipment = Shipment(
        awb=awb,
        order=order,
        purpose=ShipmentPurpose.ORDER,
        status=ShipmentStatus.CREATED,
        promised_date=promised.date(),
        created_at=events[0][2] - timedelta(hours=3) if events else utc_now(),
    )
    for item in items:
        shipment.items.append(ShipmentItem(order_item=item, quantity=item.quantity))
    db.add(shipment)
    db.flush()
    record(
        db,
        EntityType.SHIPMENT,
        shipment.id,
        None,
        ShipmentStatus.CREATED,
        ActorType.ADMIN,
        note="Packed",
    )
    previous = ShipmentStatus.CREATED
    for n, (status, city, at) in enumerate(events, start=1):
        db.add(
            TrackingEvent(
                shipment=shipment,
                courier_event_id=f"seed-{awb}-{n}",
                code=status,
                city=city,
                occurred_at=at,
                applied=True,
                raw={"event_id": f"seed-{awb}-{n}", "awb": awb, "code": status, "city": city},
            )
        )
        record(db, EntityType.SHIPMENT, shipment.id, previous, status, ActorType.COURIER)
        previous = status
        shipment.status = status
        shipment.last_event_at = at
        if status is ShipmentStatus.DELIVERED:
            shipment.delivered_at = at
    return shipment


def delivered_trail(
    start: datetime, city: str = "Pune"
) -> list[tuple[ShipmentStatus, str, datetime]]:
    return [
        (ShipmentStatus.PICKED_UP, "Mumbai", start),
        (ShipmentStatus.IN_TRANSIT, f"{city} hub", start + timedelta(days=1)),
        (ShipmentStatus.OUT_FOR_DELIVERY, city, start + timedelta(days=2, hours=2)),
        (ShipmentStatus.DELIVERED, city, start + timedelta(days=2, hours=7)),
    ]


def admin_password() -> str:
    """From DEMO_ADMIN_PASSWORD, or a random one. Never a password written in the code."""
    return get_settings().demo_admin_password or secrets.token_urlsafe(9)


def seed(db: Session, password: str) -> None:
    now = utc_now().replace(microsecond=0)
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    db.add(AdminUser(email=ADMIN_EMAIL, password_hash=hashed, name="Store admin"))

    v = add_catalog(db)
    priya = Customer(phone="9876543210", name="Priya Sharma", email="priya@example.com")
    rahul = Customer(phone="9123456780", name="Rahul Verma", email="rahul@example.com")
    ananya = Customer(phone="9988776655", name="Ananya Iyer", email="ananya@example.com")
    db.add_all([priya, rahul, ananya])

    # Priya's week: shirts delivered yesterday, jeans still on the way.
    o1 = add_order(
        db,
        "ORD-10023",
        priya,
        PaymentMethod.UPI,
        [(v["SHIRT-BLU-M"], 2), (v["JEANS-32"], 1)],
        placed_at=now - timedelta(days=5),
        discount=40_000,
        shipping=10_000,
    )
    shirts, jeans = o1.items
    add_shipment(
        db,
        o1,
        "SX100045",
        [shirts],
        delivered_trail(now - timedelta(days=3, hours=7)),
        promised=now - timedelta(days=1),
    )
    add_shipment(
        db,
        o1,
        "SX100046",
        [jeans],
        [
            (ShipmentStatus.PICKED_UP, "Mumbai", now - timedelta(days=3)),
            (ShipmentStatus.IN_TRANSIT, "Pune hub", now - timedelta(hours=20)),
        ],
        promised=now + timedelta(days=1),
    )
    o1.status = OrderStatus.PARTIALLY_DELIVERED

    # Priya's second order: confirmed, waiting to be packed.
    add_order(
        db,
        "ORD-10024",
        priya,
        PaymentMethod.COD,
        [(v["KURTA-M"], 1)],
        placed_at=now - timedelta(hours=2),
    )

    # Rahul: delivered 10 days ago, so the 7-day window has closed.
    o3 = add_order(
        db,
        "ORD-10025",
        rahul,
        PaymentMethod.CARD,
        [(v["JEANS-34"], 1)],
        placed_at=now - timedelta(days=14),
        shipping=10_000,
    )
    add_shipment(
        db,
        o3,
        "SX100031",
        list(o3.items),
        delivered_trail(now - timedelta(days=12)),
        promised=now - timedelta(days=10),
    )
    o3.status = OrderStatus.DELIVERED

    # Ananya: shirt + innerwear delivered 2 days ago; innerwear is not returnable.
    o4 = add_order(
        db,
        "ORD-10026",
        ananya,
        PaymentMethod.UPI,
        [(v["SHIRT-BLU-S"], 1), (v["INNER-M"], 1)],
        placed_at=now - timedelta(days=6),
        shipping=10_000,
    )
    add_shipment(
        db,
        o4,
        "SX100039",
        list(o4.items),
        delivered_trail(now - timedelta(days=4, hours=7)),
        promised=now - timedelta(days=2),
    )
    o4.status = OrderStatus.DELIVERED


def main() -> None:
    parser = argparse.ArgumentParser(description="Load demo data")
    parser.add_argument("--reset", action="store_true", help="empty every table first")
    args = parser.parse_args()

    with SessionLocal() as db:
        if args.reset:
            reset(db)
        elif db.scalar(select(Customer.id).limit(1)) is not None:
            raise SystemExit("The database already has data. Run with --reset to start over.")
        password = admin_password()
        seed(db, password)
        db.commit()
    print("Demo data loaded: 3 customers, 4 orders, 4 shipments.")
    print(f"Admin login: {ADMIN_EMAIL} / {password}")


if __name__ == "__main__":
    main()

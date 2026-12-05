"""Refund calculation (PRD "Refund calculation"). Pure functions: no database, no clock.

For each returned line, with A = unit price x quantity returned:
    D = order discount x A / subtotal          (the line's share of the coupon)
    T = tax rate x (A - D)                     (the tax that was paid on it)
    S = shipping fee x A / subtotal            (only for seller-fault reasons, else 0)
    line refund = A - D + T + S
Refund = sum of line refunds - F, where F = the return fee (customer-fault reasons only),
charged once per return. Never below zero.

Money is integer paise. Shares are kept as exact fractions and rounded half-up only at
the end, so rounding errors never add up across lines.
"""

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class OrderMoney:
    subtotal_paise: int
    discount_paise: int
    shipping_paise: int


@dataclass(frozen=True)
class ReturnLine:
    order_item_id: int
    unit_price_paise: int
    quantity: int


@dataclass(frozen=True)
class LineRefund:
    order_item_id: int
    item_amount_paise: int
    discount_share_paise: int  # taken off
    tax_share_paise: int  # added back
    shipping_share_paise: int  # added back (seller fault only)
    refund_paise: int


@dataclass(frozen=True)
class RefundBreakdown:
    lines: list[LineRefund]
    return_fee_paise: int  # taken off once per return
    total_paise: int


def round_half_up(value: Fraction) -> int:
    """Round to the nearest paisa; exactly half rounds up (Python's round() would not)."""
    return int((value + Fraction(1, 2)) // 1)


def calculate_refund(
    order: OrderMoney,
    lines: list[ReturnLine],
    *,
    seller_fault: bool,
    return_fee_paise: int,
    tax_rate_percent: int,
) -> RefundBreakdown:
    if not lines:
        raise ValueError("A return needs at least one line")

    tax_rate = Fraction(tax_rate_percent, 100)
    results: list[LineRefund] = []
    exact_total = Fraction(0)

    for line in lines:
        if line.quantity <= 0:
            raise ValueError("Quantity must be positive")
        amount = Fraction(line.unit_price_paise * line.quantity)
        share = amount / order.subtotal_paise if order.subtotal_paise else Fraction(0)
        discount = order.discount_paise * share
        tax = tax_rate * (amount - discount)
        shipping = order.shipping_paise * share if seller_fault else Fraction(0)
        line_exact = amount - discount + tax + shipping
        exact_total += line_exact
        results.append(
            LineRefund(
                order_item_id=line.order_item_id,
                item_amount_paise=int(amount),
                discount_share_paise=round_half_up(discount),
                tax_share_paise=round_half_up(tax),
                shipping_share_paise=round_half_up(shipping),
                refund_paise=round_half_up(line_exact),
            )
        )

    fee = 0 if seller_fault else return_fee_paise
    total = max(0, round_half_up(exact_total) - fee)
    return RefundBreakdown(lines=results, return_fee_paise=fee, total_paise=total)

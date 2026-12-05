"""Refund maths, starting from the PRD worked example.

Order: 2 shirts at Rs 1,000 and 1 pair of jeans at Rs 2,000 (subtotal Rs 4,000), coupon Rs 400,
tax 18% on Rs 3,600 = Rs 648, shipping Rs 100, total paid Rs 4,348. All amounts in paise.
"""

from fractions import Fraction

import pytest

from app.refund.calculator import OrderMoney, ReturnLine, calculate_refund, round_half_up

ORDER = OrderMoney(subtotal_paise=400_000, discount_paise=40_000, shipping_paise=10_000)
SHIRT = ReturnLine(order_item_id=51, unit_price_paise=100_000, quantity=1)
JEANS = ReturnLine(order_item_id=52, unit_price_paise=200_000, quantity=1)
FEE = 5_000
TAX = 18


def refund(lines, seller_fault, order=ORDER, fee=FEE):
    return calculate_refund(
        order, lines, seller_fault=seller_fault, return_fee_paise=fee, tax_rate_percent=TAX
    )


def test_size_issue_shirt_refunds_1012_rupees():
    result = refund([SHIRT], seller_fault=False)

    line = result.lines[0]
    assert line.item_amount_paise == 100_000
    assert line.discount_share_paise == 10_000
    assert line.tax_share_paise == 16_200
    assert line.shipping_share_paise == 0
    assert result.return_fee_paise == 5_000
    assert result.total_paise == 101_200  # Rs 1,012


def test_damaged_shirt_refunds_1087_rupees_with_shipping_and_no_fee():
    result = refund([SHIRT], seller_fault=True)

    assert result.lines[0].shipping_share_paise == 2_500
    assert result.return_fee_paise == 0
    assert result.total_paise == 108_700  # Rs 1,087


def test_fee_is_charged_once_per_return_not_per_item():
    result = refund([SHIRT, JEANS], seller_fault=False)

    # shirt 1,062 + jeans 2,124 - one fee of 50
    assert result.total_paise == 106_200 + 212_400 - 5_000


def test_returning_everything_for_a_seller_fault_gives_back_exactly_what_was_paid():
    all_items = [ReturnLine(51, 100_000, 2), JEANS]

    assert refund(all_items, seller_fault=True).total_paise == 434_800  # Rs 4,348


def test_refund_is_never_negative():
    cheap = OrderMoney(subtotal_paise=3_000, discount_paise=0, shipping_paise=0)
    socks = ReturnLine(order_item_id=1, unit_price_paise=3_000, quantity=1)  # Rs 30 + tax

    assert refund([socks], seller_fault=False, order=cheap).total_paise == 0


def test_rounding_happens_once_at_the_end():
    # Three equal items sharing a Rs 1 discount: each share is 33.33 paise.
    order = OrderMoney(subtotal_paise=300, discount_paise=100, shipping_paise=0)
    lines = [ReturnLine(i, 100, 1) for i in (1, 2, 3)]

    result = refund(lines, seller_fault=True, order=order)

    # exact: (300 - 100) * 1.18 = 236; rounding each line first would give 3 x 79 = 237
    assert result.total_paise == 236


@pytest.mark.parametrize(
    ("value", "expected"),
    [(Fraction(5, 2), 3), (Fraction(7, 2), 4), (Fraction(249, 100), 2), (Fraction(0), 0)],
)
def test_round_half_up(value, expected):
    assert round_half_up(value) == expected


def test_empty_return_is_rejected():
    with pytest.raises(ValueError):
        refund([], seller_fault=False)

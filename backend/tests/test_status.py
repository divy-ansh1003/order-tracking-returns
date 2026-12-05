"""The four state machines from Design v2 ("State machines")."""

import pytest

from app.orders.status import OrderStatus
from app.payments.status import RefundStatus
from app.returns.status import ReturnStatus
from app.shipping.status import ShipmentStatus

S = ShipmentStatus
R = ReturnStatus
O = OrderStatus  # noqa: E741


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (S.CREATED, S.PICKED_UP),
        (S.PICKED_UP, S.IN_TRANSIT),
        (S.IN_TRANSIT, S.OUT_FOR_DELIVERY),
        (S.OUT_FOR_DELIVERY, S.DELIVERED),
        (S.OUT_FOR_DELIVERY, S.DELIVERY_FAILED),
        (S.DELIVERY_FAILED, S.OUT_FOR_DELIVERY),
        (S.DELIVERY_FAILED, S.RTO_IN_TRANSIT),
        (S.RTO_IN_TRANSIT, S.RTO_DELIVERED),
    ],
)
def test_shipment_allowed_moves(current, target):
    assert current.can_transition_to(target)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (S.CREATED, S.DELIVERED),  # cannot skip steps
        (S.DELIVERED, S.IN_TRANSIT),  # a late event never moves a shipment backwards
        (S.IN_TRANSIT, S.PICKED_UP),
        (S.RTO_DELIVERED, S.OUT_FOR_DELIVERY),
    ],
)
def test_shipment_blocked_moves(current, target):
    assert not current.can_transition_to(target)


def test_final_statuses_have_no_next_step():
    for final in (S.DELIVERED, S.RTO_DELIVERED, O.DELIVERED, O.CANCELLED):
        assert final.allowed_next() == frozenset()
    for final in (R.REFUNDED, R.COMPLETED, R.REJECTED, R.CANCELLED, RefundStatus.SUCCESS):
        assert final.allowed_next() == frozenset()


def test_return_path_and_exchange_path():
    refund_path = [R.REQUESTED, R.APPROVED, R.PICKED_UP, R.RECEIVED, R.REFUND_INITIATED, R.REFUNDED]
    exchange_path = [R.RECEIVED, R.REPLACEMENT_SHIPPED, R.COMPLETED]
    for path in (refund_path, exchange_path):
        for current, target in zip(path, path[1:], strict=False):
            assert current.can_transition_to(target), f"{current} -> {target}"


def test_return_can_be_cancelled_only_before_pickup():
    assert R.APPROVED.can_transition_to(R.CANCELLED)
    assert not R.PICKED_UP.can_transition_to(R.CANCELLED)


def test_order_can_be_cancelled_only_before_shipping():
    assert O.CONFIRMED.can_transition_to(O.CANCELLED)
    assert not O.SHIPPED.can_transition_to(O.CANCELLED)


def test_failed_refund_can_be_retried():
    assert RefundStatus.INITIATED.can_transition_to(RefundStatus.FAILED)
    assert RefundStatus.FAILED.can_transition_to(RefundStatus.INITIATED)

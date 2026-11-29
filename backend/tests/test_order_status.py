"""Developer Header
HE: בדיקות לפונקציית מעברי הסטטוס של ההזמנה: כל מעבר מותר עובר, כל מעבר אחר נדחה, וסטטוס סופי לא
HE: יוצא לשום מקום.
HE: בודקות את app/domain/order_status.py (סעיף 6 באפיון); אין נקודות קצה.
EN: Tests for the order status transition function: every allowed transition passes, every other
EN: one is rejected, and final statuses have no exits. Tests app/domain/order_status.py (SPEC 6).
"""

from itertools import product

import pytest

from app.domain.enums import DeliveryType
from app.domain.order_status import (
    FINAL_STATUSES,
    INITIAL_STATUS,
    STATUS_LABELS_HE,
    InvalidStatusTransitionError,
    OrderStatus,
    allowed_next_statuses,
    assert_transition,
    can_transition,
)

S = OrderStatus
PICKUP = DeliveryType.PICKUP
DELIVERY = DeliveryType.DELIVERY
BOTH = (PICKUP, DELIVERY)

# Written out independently from the implementation, straight from SPEC section 6.
EXPECTED_ALLOWED: set[tuple[OrderStatus, OrderStatus, DeliveryType]] = {
    *((S.PENDING_APPROVAL, S.APPROVED_AWAITING_PAYMENT, d) for d in BOTH),
    *((S.PENDING_APPROVAL, S.CANCELLED, d) for d in BOTH),
    *((S.APPROVED_AWAITING_PAYMENT, S.PAID_IN_PREPARATION, d) for d in BOTH),
    *((S.APPROVED_AWAITING_PAYMENT, S.CANCELLED, d) for d in BOTH),
    (S.PAID_IN_PREPARATION, S.READY_FOR_PICKUP, PICKUP),
    (S.PAID_IN_PREPARATION, S.OUT_FOR_DELIVERY, DELIVERY),
    *((S.PAID_IN_PREPARATION, S.CANCELLED, d) for d in BOTH),
    *((S.READY_FOR_PICKUP, S.COMPLETED, d) for d in BOTH),
    *((S.OUT_FOR_DELIVERY, S.COMPLETED, d) for d in BOTH),
}

ALL_TRIPLES = list(product(OrderStatus, OrderStatus, DeliveryType))


@pytest.mark.parametrize(("current", "target", "delivery"), sorted(EXPECTED_ALLOWED))
def test_allowed_transitions_pass(
    current: OrderStatus, target: OrderStatus, delivery: DeliveryType
) -> None:
    assert can_transition(current, target, delivery)
    assert_transition(current, target, delivery)


@pytest.mark.parametrize(
    ("current", "target", "delivery"),
    [t for t in ALL_TRIPLES if t not in EXPECTED_ALLOWED],
)
def test_forbidden_transitions_are_rejected(
    current: OrderStatus, target: OrderStatus, delivery: DeliveryType
) -> None:
    assert not can_transition(current, target, delivery)
    with pytest.raises(InvalidStatusTransitionError):
        assert_transition(current, target, delivery)


def test_final_statuses_have_no_exits() -> None:
    assert FINAL_STATUSES == {S.COMPLETED, S.CANCELLED}
    for status, delivery in product(FINAL_STATUSES, DeliveryType):
        assert allowed_next_statuses(status, delivery) == frozenset()


def test_pickup_and_delivery_take_different_paths() -> None:
    assert allowed_next_statuses(S.PAID_IN_PREPARATION, PICKUP) == {
        S.READY_FOR_PICKUP,
        S.CANCELLED,
    }
    assert allowed_next_statuses(S.PAID_IN_PREPARATION, DELIVERY) == {
        S.OUT_FOR_DELIVERY,
        S.CANCELLED,
    }


def test_no_status_can_stay_the_same() -> None:
    for status, delivery in product(OrderStatus, DeliveryType):
        assert not can_transition(status, status, delivery)


def test_initial_status_and_hebrew_labels() -> None:
    assert INITIAL_STATUS is S.PENDING_APPROVAL
    assert set(STATUS_LABELS_HE) == set(OrderStatus)


def test_error_carries_both_statuses() -> None:
    with pytest.raises(InvalidStatusTransitionError) as info:
        assert_transition(S.COMPLETED, S.CANCELLED, PICKUP)
    assert info.value.current is S.COMPLETED
    assert info.value.target is S.CANCELLED

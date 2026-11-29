"""Developer Header
HE: מודול סטטוסי ההזמנה וכללי המעבר ביניהם לפי סעיף 6 באפיון; זו הפונקציה היחידה שמותר להשתמש בה
HE: לבדיקת מעבר.
HE: ישמש את נקודות הקצה של ניהול ההזמנות (משימה 11) ואת יצירת ההזמנה (משימה 8); אין לו נקודות קצה.
EN: Order statuses and the allowed transitions from SPEC section 6; this is the only place
EN: that decides whether a status change is allowed. Used by order creation (Task 8) and
EN: admin order management (Task 11); no endpoints of its own.
"""

from collections.abc import Mapping
from enum import StrEnum

from app.domain.enums import DeliveryType


class OrderStatus(StrEnum):
    PENDING_APPROVAL = "pending_approval"
    APPROVED_AWAITING_PAYMENT = "approved_awaiting_payment"
    PAID_IN_PREPARATION = "paid_in_preparation"
    READY_FOR_PICKUP = "ready_for_pickup"
    OUT_FOR_DELIVERY = "out_for_delivery"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


INITIAL_STATUS = OrderStatus.PENDING_APPROVAL

STATUS_LABELS_HE: Mapping[OrderStatus, str] = {
    OrderStatus.PENDING_APPROVAL: "ממתינה לאישור מנהל",
    OrderStatus.APPROVED_AWAITING_PAYMENT: "אושרה – ממתינה לתשלום",
    OrderStatus.PAID_IN_PREPARATION: "שולמה – בהכנה",
    OrderStatus.READY_FOR_PICKUP: "מוכנה לאיסוף",
    OrderStatus.OUT_FOR_DELIVERY: "יצאה במשלוח",
    OrderStatus.COMPLETED: "הושלמה",
    OrderStatus.CANCELLED: "בוטלה",
}

# SPEC section 6. Completed and cancelled are final.
_TRANSITIONS: Mapping[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.PENDING_APPROVAL: frozenset(
        {OrderStatus.APPROVED_AWAITING_PAYMENT, OrderStatus.CANCELLED}
    ),
    OrderStatus.APPROVED_AWAITING_PAYMENT: frozenset(
        {OrderStatus.PAID_IN_PREPARATION, OrderStatus.CANCELLED}
    ),
    OrderStatus.PAID_IN_PREPARATION: frozenset(
        {OrderStatus.READY_FOR_PICKUP, OrderStatus.OUT_FOR_DELIVERY, OrderStatus.CANCELLED}
    ),
    OrderStatus.READY_FOR_PICKUP: frozenset({OrderStatus.COMPLETED}),
    OrderStatus.OUT_FOR_DELIVERY: frozenset({OrderStatus.COMPLETED}),
    OrderStatus.COMPLETED: frozenset(),
    OrderStatus.CANCELLED: frozenset(),
}

# A status that only fits one delivery type.
_REQUIRED_DELIVERY_TYPE: Mapping[OrderStatus, DeliveryType] = {
    OrderStatus.READY_FOR_PICKUP: DeliveryType.PICKUP,
    OrderStatus.OUT_FOR_DELIVERY: DeliveryType.DELIVERY,
}

FINAL_STATUSES = frozenset(s for s, targets in _TRANSITIONS.items() if not targets)


class InvalidStatusTransitionError(ValueError):
    def __init__(self, current: OrderStatus, target: OrderStatus) -> None:
        super().__init__(f"Order status cannot change from {current} to {target}")
        self.current = current
        self.target = target


def allowed_next_statuses(
    current: OrderStatus, delivery_type: DeliveryType
) -> frozenset[OrderStatus]:
    """Statuses an order with this delivery type may move to from `current`."""
    return frozenset(
        target
        for target in _TRANSITIONS[current]
        if _REQUIRED_DELIVERY_TYPE.get(target, delivery_type) == delivery_type
    )


def can_transition(current: OrderStatus, target: OrderStatus, delivery_type: DeliveryType) -> bool:
    return target in allowed_next_statuses(current, delivery_type)


def assert_transition(
    current: OrderStatus, target: OrderStatus, delivery_type: DeliveryType
) -> None:
    """Raise InvalidStatusTransitionError unless the change is allowed."""
    if not can_transition(current, target, delivery_type):
        raise InvalidStatusTransitionError(current, target)

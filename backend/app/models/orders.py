"""Developer Header
HE: מודלי ההזמנות: הזמנה, פריטי הזמנה עם תמונת מצב קשיחה (שם, אפשרויות ומחיר), היסטוריית סטטוסים
HE: והודעות הצ'אט.
HE: ישמשו את בקשת ההזמנה והיסטוריית ההזמנות (משימה 8), הצ'אט (משימה 9) וניהול ההזמנות (משימה 11);
HE: אין להם נקודות קצה.
EN: Order models: orders, order items with a rigid snapshot (name, options, price), status history
EN: and chat messages. Order items never read back from the catalog. Used by order requests and
EN: history (Task 8), chat (Task 9) and admin order management (Task 11); no endpoints.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, Money, created_at_column, str_enum
from app.domain.enums import Actor, DeliveryType, MessageSender
from app.domain.order_status import INITIAL_STATUS, OrderStatus
from app.models.users import E164_REGEX, User


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "delivery_type = 'pickup' OR shipping_address IS NOT NULL",
            name="delivery_has_address",
        ),
        CheckConstraint(
            "status <> 'ready_for_pickup' OR delivery_type = 'pickup'",
            name="ready_for_pickup_is_pickup",
        ),
        CheckConstraint(
            "status <> 'out_for_delivery' OR delivery_type = 'delivery'",
            name="out_for_delivery_is_delivery",
        ),
        CheckConstraint("shipping_fee_snapshot >= 0", name="shipping_fee_non_negative"),
        CheckConstraint("total_amount >= 0", name="total_non_negative"),
        CheckConstraint(f"contact_phone ~ '{E164_REGEX}'", name="contact_phone_e164"),
        Index("ix_orders_status_requested_datetime", "status", "requested_datetime"),
        Index("ix_orders_user_id_created_at", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    status: Mapped[OrderStatus] = mapped_column(
        str_enum(OrderStatus, "order_status"),
        default=INITIAL_STATUS,
        server_default=INITIAL_STATUS.value,
    )
    delivery_type: Mapped[DeliveryType] = mapped_column(str_enum(DeliveryType, "delivery_type"))
    shipping_address: Mapped[str | None] = mapped_column(Text)
    requested_datetime: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    shipping_fee_snapshot: Mapped[Decimal] = mapped_column(
        Money, default=Decimal("0"), server_default="0"
    )
    total_amount: Mapped[Decimal] = mapped_column(Money)
    customer_name_snapshot: Mapped[str] = mapped_column(String(120))
    contact_phone: Mapped[str | None] = mapped_column(String(16))
    terms_accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # The Bit payment link or payment details the admin pastes on approval (Task 11).
    payment_info: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[created_at_column]
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[User] = relationship()
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", passive_deletes=True
    )
    status_history: Mapped[list["OrderStatusHistory"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="OrderStatusHistory.created_at",
    )
    messages: Mapped[list["OrderMessage"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="OrderMessage.created_at",
    )


class OrderItem(Base):
    """A snapshot line. product_id is only a back-reference and may become NULL."""

    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_price_snapshot >= 0", name="unit_price_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), index=True
    )
    product_name_snapshot: Mapped[str] = mapped_column(String(120))
    # List of {"group_name", "option_value", "price_delta" (string)} copied at order time.
    selected_options_snapshot: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, default=list, server_default="[]"
    )
    custom_text: Mapped[str | None] = mapped_column(String(200))
    quantity: Mapped[int]
    unit_price_snapshot: Mapped[Decimal] = mapped_column(Money)

    order: Mapped[Order] = relationship(back_populates="items")


class OrderStatusHistory(Base):
    __tablename__ = "order_status_history"
    __table_args__ = (
        Index("ix_order_status_history_order_id_created_at", "order_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"))
    # NULL on the first row, when the order is created.
    from_status: Mapped[OrderStatus | None] = mapped_column(str_enum(OrderStatus, "from_status"))
    to_status: Mapped[OrderStatus] = mapped_column(str_enum(OrderStatus, "to_status"))
    changed_by: Mapped[Actor] = mapped_column(str_enum(Actor, "changed_by"))
    created_at: Mapped[created_at_column]

    order: Mapped[Order] = relationship(back_populates="status_history")


class OrderMessage(Base):
    __tablename__ = "order_messages"
    __table_args__ = (
        CheckConstraint(
            "message_text IS NOT NULL OR attachment_r2_url IS NOT NULL", name="has_content"
        ),
        Index("ix_order_messages_order_id_created_at", "order_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"))
    sender: Mapped[MessageSender] = mapped_column(str_enum(MessageSender, "message_sender"))
    message_text: Mapped[str | None] = mapped_column(Text)
    attachment_r2_url: Mapped[str | None] = mapped_column(String(500))
    file_type: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[created_at_column]

    order: Mapped[Order] = relationship(back_populates="messages")

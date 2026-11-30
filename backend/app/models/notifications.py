"""Developer Header
HE: מודלי ההתראות: תיבת היוצאים (notification_outbox) שבה כל התראה נשמרת כשורה ממתינה עד שהעובד
HE: שולח אותה, ויומן ההתראות (notification_log) עם רשומה לכל ניסיון שליחה באימייל או בוואטסאפ.
HE: משמשים את שירות ההתראות ואת עובד הרקע ב-app/notifications; אין להם נקודות קצה.
EN: Notification models: the outbox (notification_outbox), where every notification waits as a
EN: pending row until the worker sends it, and the log (notification_log), with one row per email
EN: or WhatsApp send attempt. Used by the service and worker in app/notifications; no endpoints.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, created_at_column, str_enum
from app.domain.enums import Channel, NotificationStatus, NotificationType


class NotificationOutbox(Base):
    """One message to one recipient. Written in the caller's transaction, sent by the worker."""

    __tablename__ = "notification_outbox"
    __table_args__ = (
        CheckConstraint("attempts >= 0", name="attempts_non_negative"),
        Index("ix_notification_outbox_status_next_attempt_at", "status", "next_attempt_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # NULL for notifications to the admin and for login codes (no account exists yet).
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    channel: Mapped[Channel] = mapped_column(str_enum(Channel, "outbox_channel"))
    # Email address or E.164 phone number.
    address: Mapped[str] = mapped_column(String(254))
    template: Mapped[NotificationType] = mapped_column(
        str_enum(NotificationType, "outbox_template")
    )
    # Template parameters (strings). Cleared once the row is final, so login codes do not linger.
    params: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    status: Mapped[NotificationStatus] = mapped_column(
        str_enum(NotificationStatus, "outbox_status"),
        default=NotificationStatus.PENDING,
        server_default=NotificationStatus.PENDING.value,
    )
    attempts: Mapped[int] = mapped_column(default=0, server_default="0")
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Set while a worker is sending the row; a row whose lease expired is picked up again.
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[created_at_column]
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class NotificationLog(Base):
    __tablename__ = "notification_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    # NULL for notifications sent to the admin.
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    # NULL when no outbox row exists (e.g. an admin address that is not configured).
    outbox_id: Mapped[int | None] = mapped_column(
        ForeignKey("notification_outbox.id", ondelete="SET NULL"), index=True
    )
    channel: Mapped[Channel] = mapped_column(str_enum(Channel, "notification_channel"))
    template: Mapped[str] = mapped_column(String(64))
    status: Mapped[NotificationStatus] = mapped_column(
        str_enum(NotificationStatus, "notification_status")
    )
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[created_at_column]

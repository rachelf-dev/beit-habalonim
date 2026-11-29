"""Developer Header
HE: מודל יומן ההתראות (notification_log): רשומה לכל ניסיון שליחה באימייל או בוואטסאפ, כולל שגיאה אם
HE: הייתה.
HE: ישמש את שירות ההתראות (משימה 3); אין לו נקודות קצה.
EN: Notification log model (notification_log): one row per email or WhatsApp send attempt,
EN: with the error if there was one. Used by the notification service (Task 3); no endpoints.
"""

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, created_at_column, str_enum
from app.domain.enums import Channel, NotificationStatus


class NotificationLog(Base):
    __tablename__ = "notification_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    # NULL for notifications sent to the admin.
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    channel: Mapped[Channel] = mapped_column(str_enum(Channel, "notification_channel"))
    template: Mapped[str] = mapped_column(String(64))
    status: Mapped[NotificationStatus] = mapped_column(
        str_enum(NotificationStatus, "notification_status")
    )
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[created_at_column]

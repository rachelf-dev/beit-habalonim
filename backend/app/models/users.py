"""Developer Header
HE: מודל הלקוחות (users): לקוח מזוהה במייל או במספר וואטסאפ, בלי סיסמה, והחשבון נוצר בכניסה הראשונה.
HE: ישמש את התחברות הלקוחות (משימה 4), ההזמנות וההתראות; אין לו נקודות קצה.
EN: Customer model (users): a customer is identified by email or WhatsApp phone, has no password,
EN: and the account is created at the first login. Used by customer login (Task 4), orders and
EN: notifications; no endpoints.
"""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, created_at_column, str_enum
from app.domain.enums import Channel

E164_REGEX = r"^\+[1-9][0-9]{7,14}$"


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email IS NOT NULL OR whatsapp_phone IS NOT NULL", name="has_identifier"),
        CheckConstraint(f"whatsapp_phone ~ '{E164_REGEX}'", name="phone_e164"),
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        CheckConstraint("session_version >= 0", name="session_version_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    whatsapp_phone: Mapped[str | None] = mapped_column(String(16), unique=True)
    preferred_channel: Mapped[Channel] = mapped_column(str_enum(Channel, "user_channel"))
    created_at: Mapped[created_at_column]
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Copied into every session token; logout increments it, which ends all of the user's sessions.
    session_version: Mapped[int] = mapped_column(default=0, server_default="0")

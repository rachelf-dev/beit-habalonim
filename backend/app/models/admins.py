"""Developer Header
HE: מודל המנהלת (admins): כניסה בסיסמה מוצפנת, ספירת ניסיונות כושלים וחסימה זמנית; נפרד לגמרי
HE: מהלקוחות.
HE: ישמש את כניסת המנהלת ואת יצירתה בסקריפט (משימה 5); אין לו נקודות קצה.
EN: Admin model (admins): password-hash login, failed-attempt counter and temporary lockout;
EN: fully separate from customers. Used by admin login and the admin creation script (Task 5);
EN: no endpoints.
"""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, created_at_column


class Admin(Base):
    __tablename__ = "admins"
    __table_args__ = (
        CheckConstraint("failed_attempts >= 0", name="failed_attempts_non_negative"),
        CheckConstraint("email = lower(email)", name="email_lowercase"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    failed_attempts: Mapped[int] = mapped_column(default=0, server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[created_at_column]

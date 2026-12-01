"""Developer Header
HE: מודלים של המנהלת: טבלת admins (סיסמה מוצפנת, ספירת ניסיונות כושלים, חסימה זמנית וגרסת חיבור
HE: שעולה ביציאה ובאיפוס סיסמה) נפרדת לגמרי מהלקוחות, וטבלת admin_login_attempts לרישום ניסיונות
HE: כניסה לצורך הגבלת קצב לפי IP.
HE: משמשים את POST /api/admin/auth/login ושאר /api/admin/auth/*, ואת סקריפט create_admin.
EN: Admin models: the admins table (password hash, failed-attempt counter, temporary lockout and a
EN: session version bumped on logout and password reset), fully separate from customers, and the
EN: admin_login_attempts table that records login attempts for the per-IP rate limit.
EN: Used by POST /api/admin/auth/login, the rest of /api/admin/auth/* and the create_admin script.
"""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, created_at_column


class Admin(Base):
    __tablename__ = "admins"
    __table_args__ = (
        CheckConstraint("failed_attempts >= 0", name="failed_attempts_non_negative"),
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        CheckConstraint("session_version >= 0", name="session_version_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    failed_attempts: Mapped[int] = mapped_column(default=0, server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Copied into every admin session token; logout and a password reset increment it.
    session_version: Mapped[int] = mapped_column(default=0, server_default="0")
    created_at: Mapped[created_at_column]


class AdminLoginAttempt(Base):
    """One admin login attempt. Failed ones count toward the per-IP hourly limit."""

    __tablename__ = "admin_login_attempts"
    __table_args__ = (Index("ix_admin_login_attempts_ip_created_at", "ip", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    ip: Mapped[str | None] = mapped_column(String(45))
    succeeded: Mapped[bool]
    created_at: Mapped[created_at_column]

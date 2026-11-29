"""Developer Header
HE: מודל קודי ההתחברות החד-פעמיים (login_codes): הקוד נשמר מוצפן ומקושר למזהה, כי החשבון נוצר רק
HE: אחרי האימות.
HE: ישמש את נקודות הקצה של בקשת קוד ואימות קוד (משימה 4), כולל הגבלות הקצב; אין לו נקודות קצה.
EN: One-time login code model (login_codes): the code is stored hashed and keyed by identifier,
EN: because the account is created only after verification. Used by the request-code and
EN: verify-code endpoints and their rate limits (Task 4); no endpoints.
"""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, created_at_column, str_enum
from app.domain.enums import IdentifierType


class LoginCode(Base):
    __tablename__ = "login_codes"
    __table_args__ = (
        CheckConstraint("attempts >= 0", name="attempts_non_negative"),
        Index("ix_login_codes_identifier_created_at", "identifier", "created_at"),
        Index("ix_login_codes_ip_created_at", "ip", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    identifier: Mapped[str] = mapped_column(String(254))
    identifier_type: Mapped[IdentifierType] = mapped_column(
        str_enum(IdentifierType, "identifier_type")
    )
    code_hash: Mapped[str] = mapped_column(String(255))
    ip: Mapped[str | None] = mapped_column(String(45))
    attempts: Mapped[int] = mapped_column(default=0, server_default="0")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[created_at_column]

"""Developer Header
HE: מודל הגדרות החנות (store_settings): שורה אחת בלבד עם מחיר משלוח אחיד, שעות פתיחה שבועיות ופרטי
HE: החנות.
HE: ישמש את עמוד ההגדרות בממשק הניהול (משימה 10), את התחתית ואת חישוב המשלוח בהזמנה (משימה 8); אין
HE: לו נקודות קצה.
EN: Store settings model (store_settings): a single row with the flat shipping fee, weekly opening
EN: hours and store details. Used by the admin settings page (Task 10), the footer and the shipping
EN: fee at checkout (Task 8); no endpoints.
"""

from decimal import Decimal
from typing import Any

from sqlalchemy import CheckConstraint, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Money

STORE_SETTINGS_ID = 1

# Weekly opening hours: {"sun": [{"open": "09:00", "close": "19:00"}], ..., "sat": []}.
WEEKDAYS = ("sun", "mon", "tue", "wed", "thu", "fri", "sat")


class StoreSettings(Base):
    __tablename__ = "store_settings"
    __table_args__ = (
        CheckConstraint(f"id = {STORE_SETTINGS_ID}", name="single_row"),
        CheckConstraint("flat_shipping_fee >= 0", name="shipping_fee_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, default=STORE_SETTINGS_ID)
    flat_shipping_fee: Mapped[Decimal] = mapped_column(Money)
    opening_hours: Mapped[dict[str, Any]] = mapped_column(JSONB)
    store_name: Mapped[str] = mapped_column(String(120))
    store_phone: Mapped[str] = mapped_column(String(32))
    store_address: Mapped[str] = mapped_column(String(255))

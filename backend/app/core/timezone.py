"""Developer Header
HE: מודול אזור הזמן של החנות (Asia/Jerusalem) ופונקציה שמחזירה את השעה הנוכחית בו.
HE: ישמש לבדיקת תאריך ושעה מבוקשים בהזמנה ולשעות הפתיחה; אין לו נקודות קצה.
EN: Store time zone (Asia/Jerusalem) and a helper that returns the current time in it.
EN: Used for requested order date checks and opening hours; no endpoints.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

STORE_TZ = ZoneInfo("Asia/Jerusalem")


def now_in_store_tz() -> datetime:
    return datetime.now(STORE_TZ)

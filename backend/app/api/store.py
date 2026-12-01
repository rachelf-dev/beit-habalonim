"""Developer Header
HE: נקודת קצה ציבורית לפרטי החנות: שם, טלפון, כתובת ושעות פתיחה שבועיות (בלי מחיר המשלוח).
HE: GET /api/store; משמש את התחתית ואת בועת המשוב בצד הלקוח. הנתונים נערכים בהגדרות (משימה 10).
EN: Public store details endpoint: name, phone, address and weekly opening hours (no shipping fee).
EN: GET /api/store; used by the client footer and feedback bubble. Edited in settings (Task 10).
"""

import re
from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.api.deps import SessionDep
from app.models.settings import STORE_SETTINGS_ID, WEEKDAYS, StoreSettings

router = APIRouter(prefix="/api", tags=["store"])

STORE_NOT_CONFIGURED = "פרטי החנות עדיין לא הוגדרו."
_TIME = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")


class TimeRange(BaseModel):
    open: str
    close: str


class OpeningDay(BaseModel):
    day: str  # sun ... sat
    ranges: list[TimeRange]


class StoreOut(BaseModel):
    name: str
    phone: str
    address: str
    opening_hours: list[OpeningDay]


@router.get("/store")
async def store_details(session: SessionDep) -> StoreOut:
    row = await session.get(StoreSettings, STORE_SETTINGS_ID)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=STORE_NOT_CONFIGURED)
    return StoreOut(
        name=row.store_name,
        phone=row.store_phone,
        address=row.store_address,
        opening_hours=[
            OpeningDay(day=day, ranges=_ranges(row.opening_hours.get(day))) for day in WEEKDAYS
        ],
    )


def _ranges(value: Any) -> list[TimeRange]:
    """Valid "HH:MM" ranges only; anything malformed in the JSON is skipped, not shown."""
    if not isinstance(value, list):
        return []
    ranges = []
    for item in value:
        if not isinstance(item, dict):
            continue
        start, end = item.get("open"), item.get("close")
        if isinstance(start, str) and isinstance(end, str):
            if _TIME.fullmatch(start) and _TIME.fullmatch(end) and start < end:
                ranges.append(TimeRange(open=start, close=end))
    return ranges

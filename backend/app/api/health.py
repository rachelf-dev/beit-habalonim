"""Developer Header
HE: נקודת קצה לבדיקת תקינות השרת; מחזירה סטטוס "ok" בלי לגעת במסד הנתונים.
HE: נקודת הקצה: GET /api/health; משמשת את הפריסה והניטור בהמשך.
EN: Server health-check endpoint; returns an "ok" status without touching the database.
EN: Endpoint: GET /api/health; used later by deployment and monitoring.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

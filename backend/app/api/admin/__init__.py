"""Developer Header
HE: הנתב של ממשק הניהול תחת /api/admin: נקודת הכניסה היא היחידה הפתוחה, וכל נתב אחר מחובר דרך
HE: protected_router, שדורש מנהלת מחוברת (ו-CSRF לבקשות משנות) בשרת.
HE: מחבר את /api/admin/auth/* עכשיו, ואת נקודות הקצה של הקטלוג, ההגדרות וההזמנות במשימות 10 ו-11.
EN: The admin API router under /api/admin: login is the only open endpoint, and every other router
EN: is mounted through protected_router, which requires a logged-in admin (and CSRF on
EN: state-changing requests) on the server. Mounts /api/admin/auth/* now, and the catalog,
EN: settings and order endpoints in Tasks 10 and 11.
"""

from fastapi import APIRouter, Depends

from app.api.admin import auth
from app.api.admin.deps import require_admin

# Add new admin routers here, never to `router` directly.
protected_router = APIRouter(dependencies=[Depends(require_admin)])
protected_router.include_router(auth.router)

router = APIRouter(prefix="/api/admin")
router.include_router(auth.public_router)
router.include_router(protected_router)

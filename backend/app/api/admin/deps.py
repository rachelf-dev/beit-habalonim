"""Developer Header
HE: תלויות ההרשאה של ממשק הניהול: המנהלת המחוברת מתוך עוגיית המנהלת בלבד (עוגיית לקוח לא נחשבת),
HE: ובדיקת CSRF לכל בקשה משנה; require_admin מוצמדת לנתב המוגן כך שכל נקודת קצה בו נבדקת בשרת.
HE: משמשות את /api/admin/auth/logout ו-/api/admin/auth/me ואת נקודות הקצה של הניהול
HE: (משימות 10 ו-11).
EN: Admin authorization dependencies: the logged-in admin, read only from the admin cookie (a
EN: customer cookie never counts), and a CSRF check on every state-changing request; require_admin
EN: is attached to the protected router, so every endpoint under it is checked on the server.
EN: Used by /api/admin/auth/logout, /api/admin/auth/me and the admin endpoints of Tasks 10 and 11.
"""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from app.api.deps import REQUEST_NOT_VERIFIED, SessionDep, SettingsDep
from app.auth.admin_sessions import (
    ADMIN_SESSION_COOKIE,
    AdminSessionClaims,
    admin_csrf_matches,
    decode_admin_session,
)
from app.auth.sessions import CSRF_HEADER
from app.models.admins import Admin

NOT_ADMIN = "יש להתחבר לממשק הניהול כדי להמשיך."
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


@dataclass(frozen=True)
class AdminSession:
    admin: Admin
    claims: AdminSessionClaims


async def require_admin(
    request: Request, session: SessionDep, settings: SettingsDep
) -> AdminSession:
    """401 without a valid admin session; 403 for a state-changing request without CSRF."""
    token = request.cookies.get(ADMIN_SESSION_COOKIE)
    claims = decode_admin_session(token, settings) if token else None
    admin = await session.get(Admin, claims.admin_id) if claims else None
    if claims is None or admin is None or admin.session_version != claims.session_version:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=NOT_ADMIN)
    if request.method not in SAFE_METHODS and not admin_csrf_matches(
        request.headers.get(CSRF_HEADER), claims, settings
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=REQUEST_NOT_VERIFIED)
    return AdminSession(admin=admin, claims=claims)


# FastAPI caches a dependency per request, so the router-level check and this share one call.
AdminSessionDep = Annotated[AdminSession, Depends(require_admin)]

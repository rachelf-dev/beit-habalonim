"""Developer Header
HE: נקודות הקצה של כניסת המנהלת בסיסמה: כניסה (עם חסימה זמנית אחרי ניסיונות כושלים והגבלה לפי IP),
HE: יציאה שמבטלת את כל חיבורי המנהלת, והמנהלת המחוברת. אין הרשמה לממשק הניהול.
HE: POST /api/admin/auth/login, POST /api/admin/auth/logout, GET /api/admin/auth/me.
EN: Admin password login endpoints: login (with a temporary lockout after failed attempts and a
EN: per-IP limit), logout that ends every admin session, and the current admin. There is no admin
EN: registration. POST /api/admin/auth/login, POST /api/admin/auth/logout,
EN: GET /api/admin/auth/me.
"""

import math
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.admin.deps import AdminSessionDep
from app.api.deps import SessionDep, SettingsDep, client_ip, require_json_from_allowed_origin
from app.auth.admin_login import AdminLoginError, AdminLoginFailure, authenticate_admin
from app.auth.admin_sessions import (
    clear_admin_session_cookies,
    issue_admin_session,
    set_admin_session_cookies,
)
from app.auth.passwords import PASSWORD_MAX_LENGTH

# Login is the only admin endpoint that does not require an admin session.
public_router = APIRouter(prefix="/auth", tags=["admin-auth"])
# Mounted behind require_admin by app/api/admin/__init__.py.
router = APIRouter(prefix="/auth", tags=["admin-auth"])

INVALID_CREDENTIALS = "האימייל או הסיסמה שגויים."


class AdminLoginIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=PASSWORD_MAX_LENGTH)


class AdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str


@public_router.post("/login", dependencies=[Depends(require_json_from_allowed_origin)])
async def admin_login(
    body: AdminLoginIn,
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> AdminOut:
    now = _now()
    try:
        admin = await authenticate_admin(
            session, body.email, body.password, client_ip(request), settings, now
        )
    except AdminLoginError as exc:
        await session.commit()  # Keep the recorded attempt, the counter and the lockout.
        raise _login_error(exc) from exc
    await session.commit()

    token, claims = issue_admin_session(admin, settings, now)
    set_admin_session_cookies(response, token, claims, settings)
    return AdminOut.model_validate(admin)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def admin_logout(
    admin_session: AdminSessionDep, session: SessionDep, settings: SettingsDep
) -> Response:
    """Ends every admin session (all devices) and clears the cookies."""
    admin_session.admin.session_version += 1
    await session.commit()
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_admin_session_cookies(response, settings)
    return response


@router.get("/me")
async def admin_me(admin_session: AdminSessionDep) -> AdminOut:
    return AdminOut.model_validate(admin_session.admin)


def _now() -> datetime:
    return datetime.now(UTC)


def _login_error(exc: AdminLoginError) -> HTTPException:
    if exc.reason is AdminLoginFailure.INVALID:
        return HTTPException(status.HTTP_401_UNAUTHORIZED, detail=INVALID_CREDENTIALS)
    seconds = exc.retry_after_seconds or 60
    wait = _wait_text(seconds)
    if exc.reason is AdminLoginFailure.LOCKED:
        detail = f"הכניסה נחסמה זמנית אחרי ניסיונות כושלים. אפשר לנסות שוב בעוד {wait}."
    else:
        detail = f"היו יותר מדי ניסיונות כניסה. אפשר לנסות שוב בעוד {wait}."
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS, detail=detail, headers={"Retry-After": str(seconds)}
    )


def _wait_text(seconds: int) -> str:
    minutes = math.ceil(seconds / 60)
    return "דקה" if minutes <= 1 else f"{minutes} דקות"

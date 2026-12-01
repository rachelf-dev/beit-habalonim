"""Developer Header
HE: חיבור המנהלת: אסימון JWT חתום עם scope=admin בעוגיית HttpOnly ומאובטחת נפרדת מזו של הלקוחות
HE: (ברירת מחדל 24 שעות), ועוגיית CSRF שנשלחת בחזרה בכותרת X-CSRF-Token; אסימון לקוח לא מתקבל כאן
HE: ולהפך, והאסימון כולל session_version שעולה ביציאה ובאיפוס סיסמה.
HE: משמש את POST /api/admin/auth/login ו-POST /api/admin/auth/logout ואת התלויות
HE: ב-app/api/admin/deps.py.
EN: Admin session: a signed JWT with scope=admin in its own HttpOnly, Secure cookie, separate from
EN: the customer cookie (default 24 hours), plus a CSRF cookie echoed in the X-CSRF-Token header.
EN: Customer tokens are rejected here and admin tokens are rejected as customer sessions; the token
EN: carries session_version, which logout and a password reset increment. Used by
EN: POST /api/admin/auth/login, POST /api/admin/auth/logout and app/api/admin/deps.py.
"""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final

import jwt
from fastapi import Response

from app.core.config import Settings, require_secret_key
from app.models.admins import Admin

ADMIN_SESSION_COOKIE = "bh_admin_session"
ADMIN_CSRF_COOKIE = "bh_admin_csrf"

_ALGORITHM = "HS256"
_SCOPE = "admin"
# The admin works only inside the site, so the stricter SameSite mode costs nothing.
_SAMESITE: Final = "strict"


@dataclass(frozen=True)
class AdminSessionClaims:
    admin_id: int
    session_version: int
    token_id: str


def issue_admin_session(
    admin: Admin, settings: Settings, now: datetime
) -> tuple[str, AdminSessionClaims]:
    claims = AdminSessionClaims(
        admin_id=admin.id,
        session_version=admin.session_version,
        token_id=secrets.token_urlsafe(16),
    )
    payload = {
        "sub": str(claims.admin_id),
        "sv": claims.session_version,
        "jti": claims.token_id,
        "scope": _SCOPE,
        "iat": now,
        "exp": now + timedelta(hours=settings.admin_session_lifetime_hours),
    }
    token = jwt.encode(payload, require_secret_key(settings), algorithm=_ALGORITHM)
    return token, claims


def decode_admin_session(token: str, settings: Settings) -> AdminSessionClaims | None:
    """The claims of a valid, unexpired admin token, or None (a customer token is None)."""
    try:
        payload = jwt.decode(
            token,
            require_secret_key(settings),
            algorithms=[_ALGORITHM],
            options={"require": ["sub", "sv", "jti", "scope", "exp", "iat"]},
        )
        if payload["scope"] != _SCOPE:
            return None
        return AdminSessionClaims(
            admin_id=int(payload["sub"]),
            session_version=int(payload["sv"]),
            token_id=str(payload["jti"]),
        )
    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None


def admin_csrf_token_for(claims: AdminSessionClaims, settings: Settings) -> str:
    """Derived from the token id; the prefix keeps it different from a customer CSRF token."""
    key = require_secret_key(settings).encode()
    return hmac.new(key, f"admin-csrf:{claims.token_id}".encode(), hashlib.sha256).hexdigest()


def admin_csrf_matches(
    header_value: str | None, claims: AdminSessionClaims, settings: Settings
) -> bool:
    if not header_value:
        return False
    return hmac.compare_digest(header_value, admin_csrf_token_for(claims, settings))


def set_admin_session_cookies(
    response: Response, token: str, claims: AdminSessionClaims, settings: Settings
) -> None:
    max_age = settings.admin_session_lifetime_hours * 60 * 60
    cookies = (
        (ADMIN_SESSION_COOKIE, token, True),
        (ADMIN_CSRF_COOKIE, admin_csrf_token_for(claims, settings), False),
    )
    for name, value, httponly in cookies:
        response.set_cookie(
            name,
            value,
            max_age=max_age,
            path="/",
            secure=settings.session_cookie_secure,
            httponly=httponly,
            samesite=_SAMESITE,
        )


def clear_admin_session_cookies(response: Response, settings: Settings) -> None:
    for name, httponly in ((ADMIN_SESSION_COOKIE, True), (ADMIN_CSRF_COOKIE, False)):
        response.delete_cookie(
            name,
            path="/",
            secure=settings.session_cookie_secure,
            httponly=httponly,
            samesite=_SAMESITE,
        )

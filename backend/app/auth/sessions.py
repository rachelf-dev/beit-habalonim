"""Developer Header
HE: חיבור הלקוח: אסימון JWT חתום בעוגיית HttpOnly ומאובטחת לתקופה מוגדרת (ברירת מחדל 30 יום),
HE: ועוגיית CSRF שהדפדפן שולח בחזרה בכותרת X-CSRF-Token; האסימון כולל את session_version, ויציאה
HE: מבטלת אותו.
HE: משמש את POST /api/auth/verify-code ו-POST /api/auth/logout ואת התלויות ב-app/api/deps.py.
EN: Customer session: a signed JWT in an HttpOnly, Secure cookie with a configurable lifetime
EN: (default 30 days), plus a CSRF cookie the client echoes in the X-CSRF-Token header; the token
EN: carries session_version, which logout increments. Used by POST /api/auth/verify-code,
EN: POST /api/auth/logout and the dependencies in app/api/deps.py.
"""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

import jwt
from fastapi import Response

from app.core.config import Settings, require_secret_key
from app.models.users import User

SESSION_COOKIE = "bh_session"
CSRF_COOKIE = "bh_csrf"
CSRF_HEADER = "X-CSRF-Token"

_ALGORITHM = "HS256"
# Keeps customer tokens apart from the admin tokens of Task 5.
_SCOPE = "customer"


@dataclass(frozen=True)
class SessionClaims:
    user_id: int
    session_version: int
    token_id: str


def issue_session(user: User, settings: Settings, now: datetime) -> tuple[str, SessionClaims]:
    claims = SessionClaims(
        user_id=user.id, session_version=user.session_version, token_id=secrets.token_urlsafe(16)
    )
    payload = {
        "sub": str(claims.user_id),
        "sv": claims.session_version,
        "jti": claims.token_id,
        "scope": _SCOPE,
        "iat": now,
        "exp": now + timedelta(days=settings.session_lifetime_days),
    }
    token = jwt.encode(payload, require_secret_key(settings), algorithm=_ALGORITHM)
    return token, claims


def decode_session(token: str, settings: Settings) -> SessionClaims | None:
    """The claims of a valid, unexpired customer token, or None."""
    try:
        payload = jwt.decode(
            token,
            require_secret_key(settings),
            algorithms=[_ALGORITHM],
            options={"require": ["sub", "sv", "jti", "scope", "exp", "iat"]},
        )
        if payload["scope"] != _SCOPE:
            return None
        return SessionClaims(
            user_id=int(payload["sub"]),
            session_version=int(payload["sv"]),
            token_id=str(payload["jti"]),
        )
    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None


def csrf_token_for(claims: SessionClaims, settings: Settings) -> str:
    """Derived from the session token id, so a cookie planted by another site cannot match."""
    key = require_secret_key(settings).encode()
    return hmac.new(key, f"csrf:{claims.token_id}".encode(), hashlib.sha256).hexdigest()


def csrf_matches(header_value: str | None, claims: SessionClaims, settings: Settings) -> bool:
    if not header_value:
        return False
    return hmac.compare_digest(header_value, csrf_token_for(claims, settings))


def set_session_cookies(
    response: Response, token: str, claims: SessionClaims, settings: Settings
) -> None:
    max_age = settings.session_lifetime_days * 24 * 60 * 60
    # The CSRF cookie is readable by the client, which sends it back in the X-CSRF-Token header.
    cookies = (
        (SESSION_COOKIE, token, True),
        (CSRF_COOKIE, csrf_token_for(claims, settings), False),
    )
    for name, value, httponly in cookies:
        response.set_cookie(
            name,
            value,
            max_age=max_age,
            path="/",
            secure=settings.session_cookie_secure,
            httponly=httponly,
            samesite="lax",
        )


def clear_session_cookies(response: Response, settings: Settings) -> None:
    for name, httponly in ((SESSION_COOKIE, True), (CSRF_COOKIE, False)):
        response.delete_cookie(
            name,
            path="/",
            secure=settings.session_cookie_secure,
            httponly=httponly,
            samesite="lax",
        )

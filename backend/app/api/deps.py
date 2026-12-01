"""Developer Header
HE: תלויות משותפות לנקודות הקצה: Session למסד הנתונים, הגדרות, הלקוח המחובר (מתוך עוגיית החיבור),
HE: בדיקת CSRF לפעולות משנות, ובדיקת מקור (Origin) ו-JSON לנקודות הקצה של ההתחברות לפני שיש חיבור.
HE: משמשות את /api/auth/* (משימה 4) ואת נקודות הקצה של העגלה, ההזמנות והצ'אט (משימות 8 ו-9).
EN: Shared endpoint dependencies: the database session, settings, the logged-in customer (from the
EN: session cookie), the CSRF check for state-changing requests, and the Origin and JSON check for
EN: the pre-login endpoints. Used by /api/auth/* (Task 4) and the cart, order and chat endpoints
EN: (Tasks 8 and 9).
"""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.sessions import (
    CSRF_HEADER,
    SESSION_COOKIE,
    SessionClaims,
    csrf_matches,
    decode_session,
)
from app.core.config import Settings, get_settings
from app.db.session import get_session
from app.models.users import User

SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]

NOT_LOGGED_IN = "יש להתחבר כדי להמשיך."
REQUEST_NOT_VERIFIED = "לא הצלחנו לאמת את הבקשה. נא לרענן את הדף ולנסות שוב."


@dataclass(frozen=True)
class CustomerSession:
    user: User
    claims: SessionClaims


async def optional_customer_session(
    request: Request, session: SessionDep, settings: SettingsDep
) -> CustomerSession | None:
    """The session from the cookie, or None when it is missing, invalid, expired or logged out."""
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    claims = decode_session(token, settings)
    if claims is None:
        return None
    user = await session.get(User, claims.user_id)
    if user is None or user.session_version != claims.session_version:
        return None
    return CustomerSession(user=user, claims=claims)


OptionalCustomerSessionDep = Annotated[CustomerSession | None, Depends(optional_customer_session)]


async def customer_session(session: OptionalCustomerSessionDep) -> CustomerSession:
    if session is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=NOT_LOGGED_IN)
    return session


CustomerSessionDep = Annotated[CustomerSession, Depends(customer_session)]


async def current_user(session: CustomerSessionDep) -> User:
    return session.user


CurrentUserDep = Annotated[User, Depends(current_user)]


async def require_csrf(
    request: Request, session: CustomerSessionDep, settings: SettingsDep
) -> None:
    """Every state-changing request of a logged-in customer must echo the CSRF cookie."""
    if not csrf_matches(request.headers.get(CSRF_HEADER), session.claims, settings):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=REQUEST_NOT_VERIFIED)


def require_json_from_allowed_origin(request: Request, settings: SettingsDep) -> None:
    """CSRF defense for endpoints called before a session exists (login).

    A JSON body cannot be sent cross-site without a CORS preflight, and a browser always sends
    Origin on a POST, so a foreign Origin is rejected. Non-browser clients send no Origin.
    """
    content_type = request.headers.get("content-type", "")
    if content_type.split(";")[0].strip().lower() != "application/json":
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=REQUEST_NOT_VERIFIED)
    origin = request.headers.get("origin")
    if origin is not None and origin not in settings.allowed_origins:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=REQUEST_NOT_VERIFIED)


def client_ip(request: Request) -> str | None:
    # Behind a reverse proxy this must come from a trusted forwarded header (Task 14).
    return request.client.host if request.client else None

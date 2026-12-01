"""Developer Header
HE: נקודות הקצה של התחברות הלקוחות בקוד חד-פעמי, בלי סיסמה: בקשת קוד לטלפון (וואטסאפ) או למייל,
HE: אימות הקוד ופתיחת חיבור (החשבון נוצר בכניסה הראשונה), יציאה, הלקוח המחובר ושמירת השם המלא.
HE: POST /api/auth/request-code, POST /api/auth/verify-code, POST /api/auth/logout,
HE: GET /api/auth/me, PATCH /api/auth/me.
EN: Passwordless customer login endpoints: request a code for a phone (WhatsApp) or an email,
EN: verify it and start a session (the account is created at the first login), log out, read the
EN: current customer and save the full name. POST /api/auth/request-code,
EN: POST /api/auth/verify-code, POST /api/auth/logout, GET /api/auth/me, PATCH /api/auth/me.
"""

import math
import re
import unicodedata
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.deps import (
    REQUEST_NOT_VERIFIED,
    CurrentUserDep,
    OptionalCustomerSessionDep,
    SessionDep,
    SettingsDep,
    client_ip,
    require_csrf,
    require_json_from_allowed_origin,
)
from app.auth.codes import (
    CODE_LENGTH,
    CodeRejectedError,
    CodeRejection,
    RateLimitedError,
    request_code,
    verify_code,
)
from app.auth.identifiers import Identifier, InvalidIdentifierError, parse_identifier
from app.auth.sessions import (
    CSRF_HEADER,
    clear_session_cookies,
    csrf_matches,
    issue_session,
    set_session_cookies,
)
from app.domain.enums import Channel, IdentifierType

router = APIRouter(prefix="/api/auth", tags=["auth"])

INVALID_IDENTIFIER = "נא להזין מספר טלפון נייד ישראלי או כתובת מייל תקינה."
INVALID_CODE_FORMAT = f"הקוד צריך להכיל {CODE_LENGTH} ספרות."
CODE_REJECTED: dict[CodeRejection, str] = {
    CodeRejection.WRONG: "הקוד שגוי. נא לבדוק ולנסות שוב.",
    CodeRejection.EXHAUSTED: "הוזן קוד שגוי יותר מדי פעמים. נא לבקש קוד חדש.",
    CodeRejection.EXPIRED: "הקוד אינו בתוקף. נא לבקש קוד חדש.",
}
INVALID_NAME = "נא להזין שם מלא באורך 2 עד 120 תווים."
NAME_MIN_LENGTH = 2
NAME_MAX_LENGTH = 120

_CODE_PATTERN = re.compile(rf"^[0-9]{{{CODE_LENGTH}}}$")


# ----- Schemas ------------------------------------------------------------------------------


class RequestCodeIn(BaseModel):
    identifier: str = Field(max_length=320)


class RequestCodeOut(BaseModel):
    message: str
    channel: Channel
    resend_after_seconds: int


class VerifyCodeIn(BaseModel):
    identifier: str = Field(max_length=320)
    code: str = Field(max_length=32)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str | None
    email: str | None
    whatsapp_phone: str | None
    preferred_channel: Channel


class UpdateNameIn(BaseModel):
    full_name: str = Field(max_length=500)


# ----- Endpoints ----------------------------------------------------------------------------


@router.post(
    "/request-code",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_json_from_allowed_origin)],
)
async def request_login_code(
    body: RequestCodeIn, request: Request, session: SessionDep, settings: SettingsDep
) -> RequestCodeOut:
    """Identical response whether or not an account exists (the users table is never read)."""
    identifier = _parse_identifier(body.identifier)
    try:
        await request_code(session, identifier, client_ip(request), settings, _now())
    except RateLimitedError as exc:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            detail=_retry_message(exc.retry_after_seconds),
            headers={"Retry-After": str(exc.retry_after_seconds)},
        ) from exc
    await session.commit()

    if identifier.type is IdentifierType.PHONE:
        channel, where = Channel.WHATSAPP, "בוואטסאפ"
    else:
        channel, where = Channel.EMAIL, "במייל"
    return RequestCodeOut(
        message=(
            f"שלחנו לך קוד בן {CODE_LENGTH} ספרות {where}. "
            f"הקוד תקף ל-{settings.login_code_ttl_minutes} דקות."
        ),
        channel=channel,
        resend_after_seconds=settings.login_code_resend_cooldown_seconds,
    )


@router.post("/verify-code", dependencies=[Depends(require_json_from_allowed_origin)])
async def verify_login_code(
    body: VerifyCodeIn, response: Response, session: SessionDep, settings: SettingsDep
) -> UserOut:
    identifier = _parse_identifier(body.identifier)
    code = body.code.strip()
    if not _CODE_PATTERN.fullmatch(code):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=INVALID_CODE_FORMAT)

    now = _now()
    try:
        user = await verify_code(session, identifier, code, settings, now)
    except CodeRejectedError as exc:
        await session.commit()  # Keep the counted wrong attempt.
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=CODE_REJECTED[exc.reason]) from exc
    await session.commit()

    token, claims = issue_session(user, settings, now)
    set_session_cookies(response, token, claims, settings)
    return UserOut.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    customer: OptionalCustomerSessionDep,
    session: SessionDep,
    settings: SettingsDep,
) -> Response:
    """Ends every session of the customer and clears the cookies. Safe to call when logged out."""
    if customer is not None:
        if not csrf_matches(request.headers.get(CSRF_HEADER), customer.claims, settings):
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail=REQUEST_NOT_VERIFIED)
        customer.user.session_version += 1
        await session.commit()
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_session_cookies(response, settings)
    return response


@router.get("/me")
async def me(user: CurrentUserDep) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("/me", dependencies=[Depends(require_csrf)])
async def update_full_name(
    body: UpdateNameIn, user: CurrentUserDep, session: SessionDep
) -> UserOut:
    user.full_name = _normalize_name(body.full_name)
    await session.commit()
    return UserOut.model_validate(user)


# ----- Helpers ------------------------------------------------------------------------------


def _now() -> datetime:
    return datetime.now(UTC)


def _parse_identifier(raw: str) -> Identifier:
    try:
        return parse_identifier(raw)
    except InvalidIdentifierError as exc:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, detail=INVALID_IDENTIFIER
        ) from exc


def _normalize_name(raw: str) -> str:
    name = " ".join(raw.split())
    has_control = any(unicodedata.category(char).startswith("C") for char in name)
    if has_control or not NAME_MIN_LENGTH <= len(name) <= NAME_MAX_LENGTH:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=INVALID_NAME)
    return name


def _retry_message(seconds: int) -> str:
    if seconds < 60:
        wait = "כמה שניות" if seconds < 10 else f"{seconds} שניות"
    elif seconds < 120:
        wait = "דקה"
    else:
        wait = f"{math.ceil(seconds / 60)} דקות"
    return f"אפשר לבקש קוד חדש בעוד {wait}."

"""Developer Header
HE: לוגיקת הקודים החד-פעמיים: יצירת קוד בן 6 ספרות, שמירתו מוצפן (HMAC) ותקף לזמן מוגדר, שליחתו דרך
HE: שירות ההתראות, הגבלות קצב (השהיה לפני שליחה חוזרת, מכסה לשעה לפי מזהה ולפי IP) ואימות עם מגבלת
HE: ניסיונות שגויים; אחרי אימות נכון החשבון נמצא או נוצר אוטומטית.
HE: משמש את POST /api/auth/request-code ואת POST /api/auth/verify-code; אין לו נקודות קצה.
EN: One-time code logic: creates a 6-digit code, stores it hashed (HMAC) with an expiry, sends it
EN: through the notification service, enforces the rate limits (resend cooldown, hourly caps per
EN: identifier and per IP) and verifies it with a wrong-attempt limit; a correct code finds or
EN: creates the account. Used by POST /api/auth/request-code and POST /api/auth/verify-code.
"""

import hashlib
import hmac
import math
import secrets
from datetime import datetime, timedelta
from enum import StrEnum

from sqlalchemy import ColumnElement, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.identifiers import Identifier
from app.core.config import Settings, require_secret_key
from app.domain.enums import Channel, IdentifierType
from app.models.auth import LoginCode
from app.models.users import User
from app.notifications.service import NotificationService

CODE_LENGTH = 6
RATE_WINDOW = timedelta(hours=1)


class RateLimitedError(Exception):
    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(f"Rate limited; retry after {retry_after_seconds}s")
        self.retry_after_seconds = max(1, retry_after_seconds)


class CodeRejection(StrEnum):
    """Why a code was not accepted. None of these depend on whether an account exists."""

    WRONG = "wrong"  # Wrong code; attempts remain.
    EXHAUSTED = "exhausted"  # Too many wrong attempts; the code is cancelled.
    EXPIRED = "expired"  # No valid code: expired, already used, replaced, or never requested.


class CodeRejectedError(Exception):
    def __init__(self, reason: CodeRejection) -> None:
        super().__init__(reason.value)
        self.reason = reason


def generate_code() -> str:
    return f"{secrets.randbelow(10**CODE_LENGTH):0{CODE_LENGTH}d}"


def hash_code(code: str, identifier: str, settings: Settings) -> str:
    """HMAC keyed by SECRET_KEY and bound to the identifier, so a hash is useless elsewhere."""
    key = require_secret_key(settings).encode()
    return hmac.new(key, f"login-code:{identifier}:{code}".encode(), hashlib.sha256).hexdigest()


async def request_code(
    session: AsyncSession,
    identifier: Identifier,
    ip: str | None,
    settings: Settings,
    now: datetime,
) -> None:
    """Check the limits, store a new code and queue it. The caller commits.

    Never looks at the users table, so the outcome is the same for existing and new accounts.
    A new code replaces the older ones: verification only considers the newest code.
    """
    # Serialize requests for one identifier so two parallel requests cannot both pass the limits.
    await session.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
        {"key": f"login-code:{identifier.value}"},
    )
    await _check_limits(session, identifier.value, ip, settings, now)

    code = generate_code()
    session.add(
        LoginCode(
            identifier=identifier.value,
            identifier_type=identifier.type,
            code_hash=hash_code(code, identifier.value, settings),
            ip=ip,
            attempts=0,
            expires_at=now + timedelta(minutes=settings.login_code_ttl_minutes),
            created_at=now,
        )
    )
    await NotificationService(session, settings).send_login_code(
        identifier.value, identifier.type, code
    )


async def _check_limits(
    session: AsyncSession, identifier: str, ip: str | None, settings: Settings, now: datetime
) -> None:
    window_start = now - RATE_WINDOW

    latest = await session.scalar(
        select(func.max(LoginCode.created_at)).where(LoginCode.identifier == identifier)
    )
    if latest is not None:
        ready_at = latest + timedelta(seconds=settings.login_code_resend_cooldown_seconds)
        if ready_at > now:
            raise RateLimitedError(_seconds_until(ready_at, now))

    await _check_hourly_cap(
        session,
        LoginCode.identifier == identifier,
        settings.login_code_max_per_identifier_per_hour,
        window_start,
        now,
    )
    if ip is not None:
        await _check_hourly_cap(
            session, LoginCode.ip == ip, settings.login_code_max_per_ip_per_hour, window_start, now
        )


async def _check_hourly_cap(
    session: AsyncSession,
    condition: ColumnElement[bool],
    limit: int,
    window_start: datetime,
    now: datetime,
) -> None:
    row = (
        await session.execute(
            select(func.count(), func.min(LoginCode.created_at)).where(
                condition,
                LoginCode.created_at > window_start,
            )
        )
    ).one()
    count, oldest = row
    if count >= limit and oldest is not None:
        raise RateLimitedError(_seconds_until(oldest + RATE_WINDOW, now))


def _seconds_until(moment: datetime, now: datetime) -> int:
    return math.ceil((moment - now).total_seconds())


async def verify_code(
    session: AsyncSession,
    identifier: Identifier,
    code: str,
    settings: Settings,
    now: datetime,
) -> User:
    """Return the logged-in user, creating the account on the first login.

    Raises CodeRejectedError. The caller commits in both cases, so a wrong attempt is counted.
    """
    login_code = await session.scalar(
        select(LoginCode)
        .where(LoginCode.identifier == identifier.value)
        .order_by(LoginCode.created_at.desc(), LoginCode.id.desc())
        .limit(1)
        .with_for_update()
    )
    if login_code is None or login_code.used_at is not None or login_code.expires_at <= now:
        raise CodeRejectedError(CodeRejection.EXPIRED)
    if login_code.attempts >= settings.login_code_max_attempts:
        raise CodeRejectedError(CodeRejection.EXHAUSTED)

    expected = hash_code(code, identifier.value, settings)
    if not hmac.compare_digest(expected, login_code.code_hash):
        login_code.attempts += 1
        await session.flush()
        if login_code.attempts >= settings.login_code_max_attempts:
            raise CodeRejectedError(CodeRejection.EXHAUSTED)
        raise CodeRejectedError(CodeRejection.WRONG)

    login_code.used_at = now
    user = await _get_or_create_user(session, identifier)
    user.last_login_at = now
    await session.flush()
    return user


async def _get_or_create_user(session: AsyncSession, identifier: Identifier) -> User:
    column = User.email if identifier.type is IdentifierType.EMAIL else User.whatsapp_phone
    user = await session.scalar(select(User).where(column == identifier.value))
    if user is not None:
        return user

    if identifier.type is IdentifierType.EMAIL:
        user = User(email=identifier.value, preferred_channel=Channel.EMAIL)
    else:
        user = User(whatsapp_phone=identifier.value, preferred_channel=Channel.WHATSAPP)
    try:
        async with session.begin_nested():
            session.add(user)
    except IntegrityError:
        # A parallel first login created the account a moment ago.
        existing = await session.scalar(select(User).where(column == identifier.value))
        if existing is None:
            raise
        return existing
    return user

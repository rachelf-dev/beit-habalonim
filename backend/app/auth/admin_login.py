"""Developer Header
HE: לוגיקת הכניסה של המנהלת: הגבלת ניסיונות כושלים לפי IP לשעה, חסימה זמנית של החשבון אחרי מספר
HE: ניסיונות כושלים (ברירת מחדל 5 ל-15 דקות), אימות הסיסמה, איפוס המונה בהצלחה והצפנה מחדש בצורך.
HE: משמש את POST /api/admin/auth/login; אין לו נקודות קצה.
EN: Admin login logic: an hourly per-IP cap on failed attempts, a temporary account lockout after
EN: repeated failures (default 5 failures, 15 minutes), password verification, resetting the
EN: counter on success and rehashing when needed. Used by POST /api/admin/auth/login; no endpoints.
"""

import math
from datetime import datetime, timedelta
from enum import StrEnum

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.identifiers import InvalidIdentifierError, normalize_email
from app.auth.passwords import hash_password, needs_rehash, verify_password
from app.core.config import Settings
from app.models.admins import Admin, AdminLoginAttempt

RATE_WINDOW = timedelta(hours=1)


class AdminLoginFailure(StrEnum):
    INVALID = "invalid"  # Wrong email or password (never says which).
    LOCKED = "locked"  # The account is locked after too many failures.
    RATE_LIMITED = "rate_limited"  # Too many failures from this IP.


class AdminLoginError(Exception):
    def __init__(self, reason: AdminLoginFailure, retry_after_seconds: int | None = None) -> None:
        super().__init__(reason.value)
        self.reason = reason
        self.retry_after_seconds = (
            None if retry_after_seconds is None else max(1, retry_after_seconds)
        )


def normalize_admin_email(raw: str) -> str:
    """The same normalization the create_admin script stores; invalid input simply never matches."""
    try:
        return normalize_email(raw.strip())
    except InvalidIdentifierError:
        return raw.strip().lower()


async def authenticate_admin(
    session: AsyncSession,
    email: str,
    password: str,
    ip: str | None,
    settings: Settings,
    now: datetime,
) -> Admin:
    """Return the admin for a correct email and password, or raise AdminLoginError.

    Flushes the recorded attempt and counter changes; the caller commits in both cases.
    """
    if ip is not None:
        # Serialize attempts from one IP so parallel requests cannot pass the cap together.
        await session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": f"admin-login:{ip}"}
        )
        await _check_ip_limit(session, ip, settings, now)

    # The row lock serializes attempts on the account, so the counter cannot be bypassed.
    admin = await session.scalar(
        select(Admin).where(Admin.email == normalize_admin_email(email)).with_for_update()
    )

    if admin is not None and admin.locked_until is not None and admin.locked_until > now:
        await _record(session, ip, succeeded=False, now=now)
        raise AdminLoginError(AdminLoginFailure.LOCKED, _seconds_until(admin.locked_until, now))

    # Always hash, even for an unknown email, so the response time does not reveal it.
    password_ok = verify_password(admin.password_hash if admin else None, password)
    if admin is None or not password_ok:
        await _record(session, ip, succeeded=False, now=now)
        if admin is not None:
            await _count_failure(session, admin, settings, now)
        raise AdminLoginError(AdminLoginFailure.INVALID)

    await _record(session, ip, succeeded=True, now=now)
    admin.failed_attempts = 0
    admin.locked_until = None
    if needs_rehash(admin.password_hash):
        admin.password_hash = hash_password(password)
    await session.flush()
    return admin


async def _count_failure(
    session: AsyncSession, admin: Admin, settings: Settings, now: datetime
) -> None:
    admin.failed_attempts += 1
    if admin.failed_attempts < settings.admin_login_max_attempts:
        await session.flush()
        return
    # The lockout starts a fresh count, so after it expires there are full attempts again.
    admin.failed_attempts = 0
    admin.locked_until = now + timedelta(minutes=settings.admin_lockout_minutes)
    await session.flush()
    raise AdminLoginError(AdminLoginFailure.LOCKED, _seconds_until(admin.locked_until, now))


async def _check_ip_limit(
    session: AsyncSession, ip: str, settings: Settings, now: datetime
) -> None:
    count, oldest = (
        await session.execute(
            select(func.count(), func.min(AdminLoginAttempt.created_at)).where(
                AdminLoginAttempt.ip == ip,
                AdminLoginAttempt.succeeded.is_(False),
                AdminLoginAttempt.created_at > now - RATE_WINDOW,
            )
        )
    ).one()
    if count >= settings.admin_login_max_failures_per_ip_per_hour and oldest is not None:
        raise AdminLoginError(
            AdminLoginFailure.RATE_LIMITED, _seconds_until(oldest + RATE_WINDOW, now)
        )


async def _record(session: AsyncSession, ip: str | None, *, succeeded: bool, now: datetime) -> None:
    session.add(AdminLoginAttempt(ip=ip, succeeded=succeeded, created_at=now))
    await session.flush()


def _seconds_until(moment: datetime, now: datetime) -> int:
    return math.ceil((moment - now).total_seconds())

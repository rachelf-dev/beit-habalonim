"""Developer Header
HE: סקריפט יצירת המנהלת היחידה (אין הרשמה לממשק הניהול): מקבל מייל וסיסמה חזקה (הקלדה כפולה, או
HE: משתנה הסביבה ADMIN_INITIAL_PASSWORD), מסרב ליצור מנהלת שנייה, ועם --reset-password מחליף
HE: סיסמה, מסיר חסימה ומבטל את כל חיבורי המנהלת.
HE: מופעל בפקודה python -m app.scripts.create_admin; אין לו נקודות קצה.
EN: Creates the single admin (there is no admin registration): takes an email and a strong
EN: password (typed twice, or the ADMIN_INITIAL_PASSWORD environment variable), refuses to create a
EN: second admin, and with --reset-password replaces the password, clears any lockout and ends
EN: every admin session. Run with `python -m app.scripts.create_admin`; no endpoints.
"""

import argparse
import asyncio
import getpass
import os
import sys

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.identifiers import InvalidIdentifierError, normalize_email
from app.auth.passwords import WeakPasswordError, check_password_strength, hash_password
from app.core.config import Settings, get_settings
from app.db.session import get_sessionmaker
from app.models.admins import Admin

PASSWORD_ENV_VAR = "ADMIN_INITIAL_PASSWORD"


class AdminSetupError(Exception):
    """A problem the operator can fix; the message is printed as is."""


async def create_admin(
    session: AsyncSession, email: str, password: str, settings: Settings
) -> Admin:
    """Create the one admin. The caller commits."""
    email = _normalize(email)
    _check_strength(password, email, settings)
    await _lock(session)
    if await session.scalar(select(Admin.id).limit(1)) is not None:
        raise AdminSetupError(
            "An admin already exists. Use --reset-password to replace the password."
        )
    admin = Admin(email=email, password_hash=hash_password(password))
    session.add(admin)
    await session.flush()
    return admin


async def reset_admin_password(
    session: AsyncSession, password: str, settings: Settings, email: str | None = None
) -> Admin:
    """Replace the password, clear the lockout and end every admin session. The caller commits."""
    await _lock(session)
    admin = await session.scalar(select(Admin).limit(1).with_for_update())
    if admin is None:
        raise AdminSetupError("There is no admin yet. Run the script without --reset-password.")
    if email is not None and _normalize(email) != admin.email:
        raise AdminSetupError("The email does not match the existing admin.")
    _check_strength(password, admin.email, settings)
    admin.password_hash = hash_password(password)
    admin.failed_attempts = 0
    admin.locked_until = None
    admin.session_version += 1
    await session.flush()
    return admin


async def _lock(session: AsyncSession) -> None:
    # Two parallel runs cannot both see "no admin yet".
    await session.execute(text("SELECT pg_advisory_xact_lock(hashtext('create-admin'))"))


def _normalize(email: str) -> str:
    try:
        return normalize_email(email.strip())
    except InvalidIdentifierError as exc:
        raise AdminSetupError(f"Not a valid email address: {email!r}") from exc


def _check_strength(password: str, email: str, settings: Settings) -> None:
    try:
        check_password_strength(password, email, settings)
    except WeakPasswordError as exc:
        raise AdminSetupError(f"Weak password: {exc}") from exc


def read_password(settings: Settings, email: str) -> str:
    """From ADMIN_INITIAL_PASSWORD, or typed twice without echo."""
    from_env = os.environ.get(PASSWORD_ENV_VAR)
    if from_env:
        return from_env
    # Both ends must be a terminal: on Windows NUL claims to be one, and getpass would then wait
    # on the console forever.
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise AdminSetupError(f"No terminal to type the password in. Set {PASSWORD_ENV_VAR}.")
    print(f"Choose a password of at least {settings.admin_password_min_length} characters.")
    while True:
        password = getpass.getpass("Password: ")
        try:
            _check_strength(password, email, settings)
        except AdminSetupError as exc:
            print(exc)
            continue
        if getpass.getpass("Repeat the password: ") == password:
            return password
        print("The passwords do not match. Try again.")


async def run(email: str | None, reset: bool, settings: Settings) -> str:
    async with get_sessionmaker()() as session:
        if reset:
            password = read_password(settings, email or "")
            admin = await reset_admin_password(session, password, settings, email)
            message = f"The password of {admin.email} was replaced; all admin sessions ended."
        else:
            if not email:
                raise AdminSetupError("Pass --email or set ADMIN_EMAIL.")
            password = read_password(settings, _normalize(email))
            admin = await create_admin(session, email, password, settings)
            message = f"Admin {admin.email} was created."
        await session.commit()
    return message


def main() -> None:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Create the admin account, or reset its password.")
    parser.add_argument(
        "--email",
        default=None,
        help="Admin login email (default when creating: ADMIN_EMAIL from .env).",
    )
    parser.add_argument(
        "--reset-password",
        action="store_true",
        help="Replace the existing admin's password, clear any lockout and end all its sessions.",
    )
    args = parser.parse_args()
    email = args.email or (None if args.reset_password else settings.admin_email or None)
    try:
        print(asyncio.run(run(email, args.reset_password, settings)))
    except AdminSetupError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()

"""Developer Header
HE: בדיקות לכניסת המנהלת ולהרשאות ממשק הניהול מול מסד הבדיקות: כניסה, תשובה זהה לסיסמה שגויה ולמייל
HE: לא קיים, חסימה אחרי 5 ניסיונות ופקיעתה, הגבלה לפי IP, יציאה ו-CSRF, הפרדה בין אסימוני לקוח
HE: ומנהלת, חסימת לקוח מכל נקודת קצה של הניהול, וסקריפט create_admin.
HE: בודקות את POST /api/admin/auth/login, POST /api/admin/auth/logout, GET /api/admin/auth/me ואת
HE: כל נקודות הקצה תחת /api/admin.
EN: Tests for admin login and admin authorization against the test database: login, the identical
EN: response for a wrong password and an unknown email, lockout after 5 failures and its expiry,
EN: the per-IP limit, logout and CSRF, separation of customer and admin tokens, blocking customers
EN: from every admin endpoint, and the create_admin script. Tests POST /api/admin/auth/login,
EN: POST /api/admin/auth/logout, GET /api/admin/auth/me and every endpoint under /api/admin.
"""

import re
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from argon2 import PasswordHasher
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.admin import auth as admin_auth_api
from app.api.admin.auth import INVALID_CREDENTIALS
from app.api.admin.deps import NOT_ADMIN
from app.api.deps import NOT_LOGGED_IN, REQUEST_NOT_VERIFIED
from app.auth.admin_sessions import (
    ADMIN_CSRF_COOKIE,
    ADMIN_SESSION_COOKIE,
    issue_admin_session,
)
from app.auth.sessions import (
    CSRF_COOKIE,
    CSRF_HEADER,
    SESSION_COOKIE,
    csrf_token_for,
    issue_session,
)
from app.domain.enums import Channel
from app.main import create_app
from app.models.admins import Admin, AdminLoginAttempt
from app.models.users import User
from app.scripts.create_admin import AdminSetupError, create_admin, reset_admin_password
from tests.conftest import ClientFactory, make_settings

ADMIN_EMAIL = "owner@example.com"
PASSWORD = "Purple-Ribbon-Sky-42!"
NEW_PASSWORD = "Golden-Helium-Cloud-77?"
WRONG_PASSWORD = "Not-The-Right-One-99!"
LOGIN_URL = "/api/admin/auth/login"
ME_URL = "/api/admin/auth/me"
LOGOUT_URL = "/api/admin/auth/logout"
# The cookie jar stores a dotless host as "<host>.local"; see LEARNED_LESSONS.
COOKIE_DOMAIN = "testserver.local"


# ----- Helpers ------------------------------------------------------------------------------


@pytest.fixture
async def admin(sessionmaker: async_sessionmaker[AsyncSession]) -> Admin:
    async with sessionmaker() as db_session:
        created = await create_admin(db_session, ADMIN_EMAIL, PASSWORD, make_settings())
        await db_session.commit()
        return created


async def login(
    client: httpx.AsyncClient, email: str = ADMIN_EMAIL, password: str = PASSWORD
) -> httpx.Response:
    return await client.post(LOGIN_URL, json={"email": email, "password": password})


async def reload_admin(sessionmaker: async_sessionmaker[AsyncSession], admin_id: int) -> Admin:
    async with sessionmaker() as db_session:
        row = await db_session.get(Admin, admin_id)
        assert row is not None
        return row


def freeze_time(monkeypatch: pytest.MonkeyPatch, moment: datetime) -> None:
    monkeypatch.setattr(admin_auth_api, "_now", lambda: moment)


def csrf_headers(client: httpx.AsyncClient) -> dict[str, str]:
    return {CSRF_HEADER: client.cookies[ADMIN_CSRF_COOKIE]}


async def make_customer(sessionmaker: async_sessionmaker[AsyncSession]) -> User:
    async with sessionmaker() as db_session:
        user = User(email="customer@example.com", preferred_channel=Channel.EMAIL)
        db_session.add(user)
        await db_session.commit()
        return user


# ----- Login --------------------------------------------------------------------------------


async def test_login_sets_admin_cookies(
    client: httpx.AsyncClient, admin: Admin, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    response = await login(client)

    assert response.status_code == 200
    assert response.json() == {"id": admin.id, "email": ADMIN_EMAIL}
    set_cookies = response.headers.get_list("set-cookie")
    session_cookie = next(h for h in set_cookies if h.startswith(f"{ADMIN_SESSION_COOKIE}="))
    lowered = session_cookie.lower()
    assert "httponly" in lowered and "secure" in lowered and "samesite=strict" in lowered
    assert f"max-age={24 * 60 * 60}" in lowered
    csrf_cookie = next(h for h in set_cookies if h.startswith(f"{ADMIN_CSRF_COOKIE}="))
    assert "httponly" not in csrf_cookie.lower()
    # The customer cookies are untouched.
    assert SESSION_COOKIE not in client.cookies

    me = await client.get(ME_URL)
    assert me.status_code == 200
    assert me.json()["email"] == ADMIN_EMAIL

    async with sessionmaker() as db_session:
        attempts = (await db_session.scalars(select(AdminLoginAttempt))).all()
    assert [a.succeeded for a in attempts] == [True]


async def test_login_email_ignores_case_and_spaces(client: httpx.AsyncClient, admin: Admin) -> None:
    response = await login(client, email="  Owner@Example.COM ")
    assert response.status_code == 200


async def test_wrong_password_and_unknown_email_get_the_same_response(
    client: httpx.AsyncClient, admin: Admin
) -> None:
    wrong_password = await login(client, password=WRONG_PASSWORD)
    unknown_email = await login(client, email="nobody@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json() == {"detail": INVALID_CREDENTIALS}
    assert ADMIN_SESSION_COOKIE not in client.cookies


async def test_login_rejects_form_posts_and_foreign_origins(
    client: httpx.AsyncClient, admin: Admin
) -> None:
    form = await client.post(LOGIN_URL, data={"email": ADMIN_EMAIL, "password": PASSWORD})
    assert form.status_code == 415
    foreign = await client.post(
        LOGIN_URL,
        json={"email": ADMIN_EMAIL, "password": PASSWORD},
        headers={"Origin": "https://evil.example"},
    )
    assert foreign.status_code == 403


async def test_login_rehashes_an_outdated_hash(
    client: httpx.AsyncClient, admin: Admin, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    old_hash = PasswordHasher(time_cost=1, memory_cost=8 * 1024).hash(PASSWORD)
    async with sessionmaker() as db_session:
        row = await db_session.get(Admin, admin.id)
        assert row is not None
        row.password_hash = old_hash
        await db_session.commit()

    assert (await login(client)).status_code == 200
    assert (await reload_admin(sessionmaker, admin.id)).password_hash != old_hash
    assert (await login(client)).status_code == 200


# ----- Lockout ------------------------------------------------------------------------------


async def test_five_failures_lock_the_account(
    client: httpx.AsyncClient, admin: Admin, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    for _ in range(4):
        assert (await login(client, password=WRONG_PASSWORD)).status_code == 401
    assert (await reload_admin(sessionmaker, admin.id)).failed_attempts == 4

    fifth = await login(client, password=WRONG_PASSWORD)
    assert fifth.status_code == 429
    assert "נחסמה" in fifth.json()["detail"]
    assert 14 * 60 < int(fifth.headers["Retry-After"]) <= 15 * 60

    # While locked, even the right password is refused.
    locked = await login(client)
    assert locked.status_code == 429
    assert ADMIN_SESSION_COOKIE not in client.cookies
    row = await reload_admin(sessionmaker, admin.id)
    assert row.locked_until is not None


async def test_lockout_expires_after_15_minutes(
    client: httpx.AsyncClient,
    admin: Admin,
    sessionmaker: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start = datetime.now(UTC)
    freeze_time(monkeypatch, start)
    for _ in range(5):
        await login(client, password=WRONG_PASSWORD)

    freeze_time(monkeypatch, start + timedelta(minutes=14, seconds=59))
    assert (await login(client)).status_code == 429

    freeze_time(monkeypatch, start + timedelta(minutes=15, seconds=1))
    # After the lockout the count starts over: one wrong attempt does not lock again.
    assert (await login(client, password=WRONG_PASSWORD)).status_code == 401
    assert (await login(client)).status_code == 200
    row = await reload_admin(sessionmaker, admin.id)
    assert row.failed_attempts == 0
    assert row.locked_until is None


async def test_success_resets_the_failure_count(
    client: httpx.AsyncClient, admin: Admin, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    for _ in range(4):
        await login(client, password=WRONG_PASSWORD)
    assert (await login(client)).status_code == 200
    assert (await reload_admin(sessionmaker, admin.id)).failed_attempts == 0
    for _ in range(4):
        assert (await login(client, password=WRONG_PASSWORD)).status_code == 401


async def test_lockout_numbers_come_from_settings(
    client_factory: ClientFactory, admin: Admin
) -> None:
    async with client_factory(admin_login_max_attempts=2, admin_lockout_minutes=1) as client:
        assert (await login(client, password=WRONG_PASSWORD)).status_code == 401
        locked = await login(client, password=WRONG_PASSWORD)
        assert locked.status_code == 429
        assert int(locked.headers["Retry-After"]) <= 60


# ----- Per-IP limit -------------------------------------------------------------------------


async def test_failures_per_ip_are_limited(client_factory: ClientFactory, admin: Admin) -> None:
    ip = "198.51.100.20"
    async with client_factory(ip=ip, admin_login_max_failures_per_ip_per_hour=3) as client:
        for _ in range(3):
            assert (await login(client, email="guess@example.com")).status_code == 401
        limited = await login(client)
        assert limited.status_code == 429
        assert "יותר מדי" in limited.json()["detail"]
        assert int(limited.headers["Retry-After"]) > 59 * 60

    # Another IP is not affected, and the unknown emails did not lock the real account.
    async with client_factory(
        ip="198.51.100.21", admin_login_max_failures_per_ip_per_hour=3
    ) as other:
        assert (await login(other)).status_code == 200


async def test_ip_limit_counts_only_the_last_hour(
    client_factory: ClientFactory, admin: Admin, monkeypatch: pytest.MonkeyPatch
) -> None:
    start = datetime.now(UTC)
    async with client_factory(admin_login_max_failures_per_ip_per_hour=2) as client:
        freeze_time(monkeypatch, start)
        for _ in range(2):
            await login(client, email="guess@example.com")
        assert (await login(client)).status_code == 429

        freeze_time(monkeypatch, start + timedelta(hours=1, seconds=1))
        assert (await login(client)).status_code == 200


# ----- Session, logout and CSRF -------------------------------------------------------------


async def test_logout_requires_csrf_and_ends_every_session(
    client_factory: ClientFactory, admin: Admin
) -> None:
    async with client_factory() as laptop, client_factory() as phone:
        assert (await login(laptop)).status_code == 200
        assert (await login(phone)).status_code == 200

        without_csrf = await laptop.post(LOGOUT_URL)
        assert without_csrf.status_code == 403
        assert without_csrf.json() == {"detail": REQUEST_NOT_VERIFIED}

        stolen_token = laptop.cookies[ADMIN_SESSION_COOKIE]
        logout = await laptop.post(LOGOUT_URL, headers=csrf_headers(laptop))
        assert logout.status_code == 204
        assert ADMIN_SESSION_COOKIE not in laptop.cookies

        assert (await phone.get(ME_URL)).status_code == 401
        laptop.cookies.set(ADMIN_SESSION_COOKIE, stolen_token, domain=COOKIE_DOMAIN)
        assert (await laptop.get(ME_URL)).status_code == 401


async def test_customer_csrf_token_does_not_pass_the_admin_check(
    client: httpx.AsyncClient, admin: Admin, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    await login(client)
    user = await make_customer(sessionmaker)
    _, customer_claims = issue_session(user, make_settings(), datetime.now(UTC))

    response = await client.post(
        LOGOUT_URL, headers={CSRF_HEADER: csrf_token_for(customer_claims, make_settings())}
    )
    assert response.status_code == 403


async def test_expired_and_tampered_admin_tokens_are_rejected(
    client: httpx.AsyncClient, admin: Admin
) -> None:
    settings = make_settings()
    expired, _ = issue_admin_session(admin, settings, datetime.now(UTC) - timedelta(hours=25))
    client.cookies.set(ADMIN_SESSION_COOKIE, expired, domain=COOKIE_DOMAIN)
    assert (await client.get(ME_URL)).status_code == 401

    valid, _ = issue_admin_session(admin, settings, datetime.now(UTC))
    tampered = valid[:-2] + ("AA" if valid[-2:] != "AA" else "BB")
    client.cookies.set(ADMIN_SESSION_COOKIE, tampered, domain=COOKIE_DOMAIN)
    assert (await client.get(ME_URL)).status_code == 401


async def test_admin_session_is_not_a_customer_session(
    client: httpx.AsyncClient, admin: Admin
) -> None:
    await login(client)
    assert (await client.get("/api/auth/me")).status_code == 401

    client.cookies.set(SESSION_COOKIE, client.cookies[ADMIN_SESSION_COOKIE], domain=COOKIE_DOMAIN)
    response = await client.get("/api/auth/me")
    assert response.status_code == 401
    assert response.json() == {"detail": NOT_LOGGED_IN}


# ----- Role enforcement: no customer reaches an admin endpoint ------------------------------

PUBLIC_ADMIN_PATHS = {LOGIN_URL}


HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def all_admin_operations() -> list[tuple[str, str]]:
    """Every (method, path) under /api/admin, from the OpenAPI schema.

    FastAPI 0.165 no longer flattens included routers into app.routes (see LEARNED_LESSONS), so
    the public schema is the stable way to list them. New admin endpoints are picked up here
    automatically; one hidden with include_in_schema=False would not be.
    """
    paths = create_app().openapi()["paths"]
    return [
        (method.upper(), path)
        for path, operations in paths.items()
        if path.startswith("/api/admin")
        for method in operations
        if method in HTTP_METHODS
    ]


def protected_admin_operations() -> list[tuple[str, str]]:
    return [
        (method, re.sub(r"\{[^}]+\}", "1", path))
        for method, path in all_admin_operations()
        if path not in PUBLIC_ADMIN_PATHS
    ]


ADMIN_ROUTES = protected_admin_operations()


def test_admin_route_listing_is_complete() -> None:
    operations = set(all_admin_operations())
    # The public list is not stale, and the known protected endpoints are found.
    assert ("POST", LOGIN_URL) in operations
    assert {("GET", ME_URL), ("POST", LOGOUT_URL)} <= set(ADMIN_ROUTES)


CookieSetter = Callable[[httpx.AsyncClient, str, str], None]


def no_cookie(client: httpx.AsyncClient, token: str, csrf: str) -> None:
    return None


def customer_cookie(client: httpx.AsyncClient, token: str, csrf: str) -> None:
    client.cookies.set(SESSION_COOKIE, token, domain=COOKIE_DOMAIN)
    client.cookies.set(CSRF_COOKIE, csrf, domain=COOKIE_DOMAIN)


def customer_token_in_admin_cookie(client: httpx.AsyncClient, token: str, csrf: str) -> None:
    client.cookies.set(ADMIN_SESSION_COOKIE, token, domain=COOKIE_DOMAIN)
    client.cookies.set(ADMIN_CSRF_COOKIE, csrf, domain=COOKIE_DOMAIN)


@pytest.mark.parametrize(("method", "path"), ADMIN_ROUTES)
@pytest.mark.parametrize(
    "set_cookies",
    [no_cookie, customer_cookie, customer_token_in_admin_cookie],
    ids=["anonymous", "customer-cookie", "customer-token-in-admin-cookie"],
)
async def test_customers_cannot_reach_admin_endpoints(
    client: httpx.AsyncClient,
    admin: Admin,
    sessionmaker: async_sessionmaker[AsyncSession],
    method: str,
    path: str,
    set_cookies: CookieSetter,
) -> None:
    settings = make_settings()
    user = await make_customer(sessionmaker)
    token, claims = issue_session(user, settings, datetime.now(UTC))

    csrf = csrf_token_for(claims, settings)
    set_cookies(client, token, csrf)
    # A logged-in customer can reach customer endpoints, so the token itself is valid.
    if set_cookies is customer_cookie:
        assert (await client.get("/api/auth/me")).status_code == 200

    response = await client.request(method, path, headers={CSRF_HEADER: csrf}, json={})
    assert response.status_code == 401, (method, path)
    assert response.json() == {"detail": NOT_ADMIN}


async def test_users_table_has_no_password_column() -> None:
    assert "password_hash" not in User.__table__.columns
    assert not any("password" in name for name in User.__table__.columns.keys())


# ----- create_admin script ------------------------------------------------------------------


async def test_create_admin_stores_a_hash(session: AsyncSession) -> None:
    created = await create_admin(session, " Owner@Example.com ", PASSWORD, make_settings())
    assert created.email == ADMIN_EMAIL
    assert created.password_hash.startswith("$argon2id$")
    assert PASSWORD not in created.password_hash


async def test_create_admin_rejects_a_weak_password(session: AsyncSession) -> None:
    with pytest.raises(AdminSetupError, match="Weak password"):
        await create_admin(session, ADMIN_EMAIL, "short", make_settings())
    assert await session.scalar(select(func.count()).select_from(Admin)) == 0


async def test_create_admin_rejects_an_invalid_email(session: AsyncSession) -> None:
    with pytest.raises(AdminSetupError, match="valid email"):
        await create_admin(session, "not-an-email", PASSWORD, make_settings())


async def test_there_is_only_one_admin(session: AsyncSession) -> None:
    await create_admin(session, ADMIN_EMAIL, PASSWORD, make_settings())
    with pytest.raises(AdminSetupError, match="already exists"):
        await create_admin(session, "second@example.com", PASSWORD, make_settings())


async def test_reset_password_clears_lockout_and_ends_sessions(
    client_factory: ClientFactory, admin: Admin, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    async with client_factory() as logged_in, client_factory(ip="198.51.100.30") as attacker:
        assert (await login(logged_in)).status_code == 200
        for _ in range(5):
            await login(attacker, password=WRONG_PASSWORD)
        assert (await login(attacker)).status_code == 429

        async with sessionmaker() as db_session:
            await reset_admin_password(db_session, NEW_PASSWORD, make_settings(), ADMIN_EMAIL)
            await db_session.commit()

        assert (await logged_in.get(ME_URL)).status_code == 401
        assert (await login(logged_in)).status_code == 401
        assert (await login(logged_in, password=NEW_PASSWORD)).status_code == 200


async def test_reset_password_checks_the_email_and_strength(
    session: AsyncSession, admin: Admin
) -> None:
    with pytest.raises(AdminSetupError, match="does not match"):
        await reset_admin_password(session, NEW_PASSWORD, make_settings(), "other@example.com")
    with pytest.raises(AdminSetupError, match="Weak password"):
        await reset_admin_password(session, "short", make_settings())


async def test_reset_password_needs_an_existing_admin(session: AsyncSession) -> None:
    with pytest.raises(AdminSetupError, match="no admin yet"):
        await reset_admin_password(session, NEW_PASSWORD, make_settings())

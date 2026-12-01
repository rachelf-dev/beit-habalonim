"""Developer Header
HE: בדיקות להתחברות הלקוחות בקוד חד-פעמי מול מסד הבדיקות: טלפון ומייל, יצירת חשבון בכניסה הראשונה
HE: ושימוש חוזר בו, קוד שפג תוקפו, שכבר שומש או שהוחלף, קוד שגוי ומגבלת ניסיונות, הגבלות קצב, תשובה
HE: זהה לחשבון קיים ולא קיים, CSRF, שמירת שם ויציאה.
HE: בודקות את POST /api/auth/request-code, POST /api/auth/verify-code, POST /api/auth/logout,
HE: GET /api/auth/me ו-PATCH /api/auth/me.
EN: Tests for one-time-code customer login against the test database: phone and email, account
EN: creation at the first login and reuse after it, expired, reused and replaced codes, wrong codes
EN: and the attempt limit, rate limits, the identical response for existing and missing accounts,
EN: CSRF, saving the name and logout. Tests POST /api/auth/request-code,
EN: POST /api/auth/verify-code, POST /api/auth/logout, GET /api/auth/me and PATCH /api/auth/me.
"""

from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.auth import CODE_REJECTED, INVALID_IDENTIFIER
from app.api.deps import NOT_LOGGED_IN, REQUEST_NOT_VERIFIED
from app.auth import codes
from app.auth.codes import CodeRejection
from app.auth.sessions import CSRF_COOKIE, CSRF_HEADER, SESSION_COOKIE, issue_session
from app.core.config import Settings, get_settings
from app.db.session import get_session
from app.domain.enums import Channel, NotificationType
from app.main import create_app
from app.models.auth import LoginCode
from app.models.notifications import NotificationOutbox
from app.models.users import User

PHONE_INPUT = "054-123 4567"
PHONE = "+972541234567"
EMAIL_INPUT = "Dana.Levi@Example.COM"
EMAIL = "dana.levi@example.com"
ORIGIN = "http://localhost:5173"

ClientFactory = Callable[..., Any]


def make_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "secret_key": "test-secret-key-that-is-long-enough-1234567890",
        "session_cookie_secure": True,
        "cors_origins": ORIGIN,
        "login_code_ttl_minutes": 10,
        "login_code_max_attempts": 3,
        "login_code_resend_cooldown_seconds": 0,
        "login_code_max_per_identifier_per_hour": 5,
        "login_code_max_per_ip_per_hour": 20,
        "admin_email": "",
        "admin_whatsapp_phone": "",
    }
    values.update(overrides)
    return Settings(**values)


@pytest.fixture
def client_factory(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> Iterator[ClientFactory]:
    """Builds an HTTPS test client whose requests use the test transaction and given settings."""

    @asynccontextmanager
    async def factory(
        ip: str = "203.0.113.10", **overrides: Any
    ) -> AsyncIterator[httpx.AsyncClient]:
        app = create_app()
        settings = make_settings(**overrides)

        async def session_override() -> AsyncIterator[AsyncSession]:
            async with sessionmaker() as db_session:
                yield db_session

        app.dependency_overrides[get_session] = session_override
        app.dependency_overrides[get_settings] = lambda: settings
        transport = httpx.ASGITransport(app=app, client=(ip, 50000))
        async with httpx.AsyncClient(
            transport=transport, base_url="https://testserver", headers={"Origin": ORIGIN}
        ) as client:
            yield client

    yield factory


@pytest.fixture
async def client(client_factory: ClientFactory) -> AsyncIterator[httpx.AsyncClient]:
    async with client_factory() as test_client:
        yield test_client


# ----- Helpers ------------------------------------------------------------------------------


async def latest_code(sessionmaker: async_sessionmaker[AsyncSession], address: str) -> str:
    """The plain code, read from the queued notification (the worker is not running)."""
    async with sessionmaker() as db_session:
        row = await db_session.scalar(
            select(NotificationOutbox)
            .where(
                NotificationOutbox.address == address,
                NotificationOutbox.template == NotificationType.LOGIN_CODE,
            )
            .order_by(NotificationOutbox.id.desc())
            .limit(1)
        )
        assert row is not None and row.params is not None
        return str(row.params["code"])


def other_code(code: str) -> str:
    return f"{(int(code) + 1) % 1_000_000:06d}"


async def request_code(client: httpx.AsyncClient, identifier: str) -> httpx.Response:
    return await client.post("/api/auth/request-code", json={"identifier": identifier})


async def verify(client: httpx.AsyncClient, identifier: str, code: str) -> httpx.Response:
    return await client.post("/api/auth/verify-code", json={"identifier": identifier, "code": code})


async def login(
    client: httpx.AsyncClient,
    sessionmaker: async_sessionmaker[AsyncSession],
    identifier: str,
    address: str,
) -> httpx.Response:
    assert (await request_code(client, identifier)).status_code == 202
    response = await verify(client, identifier, await latest_code(sessionmaker, address))
    assert response.status_code == 200, response.text
    return response


async def load_user(sessionmaker: async_sessionmaker[AsyncSession], user_id: int) -> User:
    async with sessionmaker() as db_session:
        user = await db_session.get(User, user_id)
        assert user is not None
        return user


async def shift_codes(
    sessionmaker: async_sessionmaker[AsyncSession], identifier: str, **values: datetime
) -> None:
    async with sessionmaker() as db_session:
        await db_session.execute(
            update(LoginCode).where(LoginCode.identifier == identifier).values(**values)
        )
        await db_session.commit()


def csrf_headers(client: httpx.AsyncClient) -> dict[str, str]:
    return {CSRF_HEADER: client.cookies[CSRF_COOKIE]}


# ----- Requesting a code --------------------------------------------------------------------


async def test_phone_gets_the_code_on_whatsapp(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    response = await request_code(client, PHONE_INPUT)

    assert response.status_code == 202
    assert response.json()["channel"] == "whatsapp"
    async with sessionmaker() as db_session:
        outbox = (await db_session.scalars(select(NotificationOutbox))).all()
        login_code = await db_session.scalar(select(LoginCode))
    assert [(row.channel, row.address) for row in outbox] == [(Channel.WHATSAPP, PHONE)]
    assert outbox[0].params is not None
    code = outbox[0].params["code"]
    assert len(code) == 6 and code.isdigit()
    assert outbox[0].params["minutes"] == "10"
    assert login_code is not None and login_code.identifier == PHONE
    assert code not in login_code.code_hash
    assert login_code.expires_at - login_code.created_at == timedelta(minutes=10)


async def test_email_gets_the_code_by_email(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    response = await request_code(client, EMAIL_INPUT)

    assert response.status_code == 202
    assert response.json()["channel"] == "email"
    async with sessionmaker() as db_session:
        outbox = (await db_session.scalars(select(NotificationOutbox))).all()
    assert [(row.channel, row.address) for row in outbox] == [(Channel.EMAIL, EMAIL)]


@pytest.mark.parametrize("identifier", ["03-1234567", "+14155552671", "dana@", "hello"])
async def test_invalid_identifier_is_rejected_in_hebrew(
    client: httpx.AsyncClient, identifier: str
) -> None:
    response = await request_code(client, identifier)
    assert response.status_code == 422
    assert response.json() == {"detail": INVALID_IDENTIFIER}


async def test_response_is_identical_for_existing_and_missing_accounts(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    async with sessionmaker() as db_session:
        db_session.add(User(email="existing@example.com", preferred_channel=Channel.EMAIL))
        await db_session.commit()

    existing = await request_code(client, "existing@example.com")
    missing = await request_code(client, "missing@example.com")

    assert existing.status_code == missing.status_code == 202
    assert existing.content == missing.content
    assert existing.headers.get("set-cookie") is None
    assert missing.headers.get("set-cookie") is None


# ----- Verifying and accounts ---------------------------------------------------------------


async def test_first_login_creates_the_account_and_the_next_reuses_it(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    first = await login(client, sessionmaker, PHONE_INPUT, PHONE)
    body = first.json()
    assert body["whatsapp_phone"] == PHONE
    assert body["email"] is None
    assert body["full_name"] is None
    assert body["preferred_channel"] == "whatsapp"
    first_user = await load_user(sessionmaker, body["id"])
    assert first_user.last_login_at is not None
    first_login_at = first_user.last_login_at

    second = await login(client, sessionmaker, "+972541234567", PHONE)

    assert second.json()["id"] == body["id"]
    async with sessionmaker() as db_session:
        assert await db_session.scalar(select(func.count()).select_from(User)) == 1
    second_user = await load_user(sessionmaker, body["id"])
    assert second_user.last_login_at is not None
    assert second_user.last_login_at > first_login_at


async def test_email_login_creates_an_email_account(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    response = await login(client, sessionmaker, EMAIL_INPUT, EMAIL)

    body = response.json()
    assert body["email"] == EMAIL
    assert body["whatsapp_phone"] is None
    assert body["preferred_channel"] == "email"
    assert SESSION_COOKIE in client.cookies
    assert CSRF_COOKIE in client.cookies
    session_cookie = next(h for h in response.headers.get_list("set-cookie") if SESSION_COOKIE in h)
    assert "HttpOnly" in session_cookie
    assert "Secure" in session_cookie
    assert "SameSite=lax" in session_cookie
    assert f"Max-Age={30 * 24 * 60 * 60}" in session_cookie


async def test_expired_code_is_rejected(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    await request_code(client, EMAIL)
    code = await latest_code(sessionmaker, EMAIL)
    await shift_codes(sessionmaker, EMAIL, expires_at=datetime.now(UTC) - timedelta(seconds=1))

    response = await verify(client, EMAIL, code)

    assert response.status_code == 400
    assert response.json() == {"detail": CODE_REJECTED[CodeRejection.EXPIRED]}
    assert SESSION_COOKIE not in client.cookies


async def test_code_cannot_be_used_twice(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    await request_code(client, EMAIL)
    code = await latest_code(sessionmaker, EMAIL)
    assert (await verify(client, EMAIL, code)).status_code == 200

    response = await verify(client, EMAIL, code)

    assert response.status_code == 400
    assert response.json() == {"detail": CODE_REJECTED[CodeRejection.EXPIRED]}


async def test_new_code_replaces_the_previous_one(
    client: httpx.AsyncClient,
    sessionmaker: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    issued = iter(["111111", "222222"])
    monkeypatch.setattr(codes, "generate_code", lambda: next(issued))
    await request_code(client, EMAIL)
    await request_code(client, EMAIL)

    assert (await verify(client, EMAIL, "111111")).status_code == 400
    assert (await verify(client, EMAIL, "222222")).status_code == 200


async def test_code_for_another_identifier_is_rejected(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    await request_code(client, EMAIL)
    code = await latest_code(sessionmaker, EMAIL)

    response = await verify(client, "someone.else@example.com", code)

    assert response.status_code == 400
    assert response.json() == {"detail": CODE_REJECTED[CodeRejection.EXPIRED]}


async def test_wrong_code_counts_attempts_and_cancels_at_the_limit(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    await request_code(client, EMAIL)
    code = await latest_code(sessionmaker, EMAIL)
    wrong = other_code(code)

    first = await verify(client, EMAIL, wrong)
    second = await verify(client, EMAIL, wrong)
    third = await verify(client, EMAIL, wrong)
    correct_after_limit = await verify(client, EMAIL, code)

    assert first.json() == {"detail": CODE_REJECTED[CodeRejection.WRONG]}
    assert second.json() == {"detail": CODE_REJECTED[CodeRejection.WRONG]}
    assert third.json() == {"detail": CODE_REJECTED[CodeRejection.EXHAUSTED]}
    assert correct_after_limit.status_code == 400
    assert correct_after_limit.json() == {"detail": CODE_REJECTED[CodeRejection.EXHAUSTED]}
    async with sessionmaker() as db_session:
        login_code = await db_session.scalar(select(LoginCode))
        assert login_code is not None
        assert login_code.attempts == 3
        assert login_code.used_at is None
        assert await db_session.scalar(select(func.count()).select_from(User)) == 0


async def test_wrong_attempts_below_the_limit_still_allow_the_right_code(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    await request_code(client, EMAIL)
    code = await latest_code(sessionmaker, EMAIL)
    await verify(client, EMAIL, other_code(code))

    assert (await verify(client, EMAIL, code)).status_code == 200


@pytest.mark.parametrize("code", ["12345", "1234567", "abcdef", ""])
async def test_malformed_code_is_rejected_without_counting_an_attempt(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession], code: str
) -> None:
    await request_code(client, EMAIL)

    response = await verify(client, EMAIL, code)

    assert response.status_code == 422
    async with sessionmaker() as db_session:
        login_code = await db_session.scalar(select(LoginCode))
        assert login_code is not None and login_code.attempts == 0


# ----- Rate limits --------------------------------------------------------------------------


async def test_resend_needs_a_cooldown(
    client_factory: ClientFactory, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    async with client_factory(login_code_resend_cooldown_seconds=60) as client:
        assert (await request_code(client, EMAIL)).status_code == 202
        too_soon = await request_code(client, EMAIL)
        assert too_soon.status_code == 429
        assert 55 <= int(too_soon.headers["Retry-After"]) <= 60

        await shift_codes(sessionmaker, EMAIL, created_at=datetime.now(UTC) - timedelta(seconds=61))
        assert (await request_code(client, EMAIL)).status_code == 202


async def test_codes_per_identifier_per_hour_are_limited(
    client_factory: ClientFactory, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    async with client_factory(login_code_max_per_identifier_per_hour=3) as client:
        for _ in range(3):
            assert (await request_code(client, EMAIL)).status_code == 202
        assert (await request_code(client, EMAIL)).status_code == 429
        # Other identifiers are not affected.
        assert (await request_code(client, "other@example.com")).status_code == 202

        await shift_codes(sessionmaker, EMAIL, created_at=datetime.now(UTC) - timedelta(minutes=61))
        assert (await request_code(client, EMAIL)).status_code == 202


async def test_codes_per_ip_per_hour_are_limited(client_factory: ClientFactory) -> None:
    async with client_factory(ip="198.51.100.7", login_code_max_per_ip_per_hour=2) as client:
        assert (await request_code(client, "a@example.com")).status_code == 202
        assert (await request_code(client, "b@example.com")).status_code == 202
        blocked = await request_code(client, "c@example.com")
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers

    async with client_factory(ip="198.51.100.8", login_code_max_per_ip_per_hour=2) as client:
        assert (await request_code(client, "c@example.com")).status_code == 202


async def test_rate_limit_does_not_reveal_accounts(
    client_factory: ClientFactory, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    async with sessionmaker() as db_session:
        db_session.add(User(email="existing@example.com", preferred_channel=Channel.EMAIL))
        await db_session.commit()

    async with client_factory(login_code_resend_cooldown_seconds=60) as client:
        await request_code(client, "existing@example.com")
        await request_code(client, "missing@example.com")
        existing = await request_code(client, "existing@example.com")
        missing = await request_code(client, "missing@example.com")

    assert existing.status_code == missing.status_code == 429
    assert existing.json() == missing.json()


# ----- Pre-login CSRF checks ----------------------------------------------------------------


async def test_login_endpoints_reject_a_foreign_origin(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/auth/request-code",
        json={"identifier": EMAIL},
        headers={"Origin": "https://evil.example"},
    )
    assert response.status_code == 403
    assert response.json() == {"detail": REQUEST_NOT_VERIFIED}


async def test_login_endpoints_reject_form_posts(client: httpx.AsyncClient) -> None:
    response = await client.post("/api/auth/verify-code", data={"identifier": EMAIL, "code": "1"})
    assert response.status_code == 415


# ----- Session, name and logout -------------------------------------------------------------


async def test_me_requires_login(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/auth/me")
    assert response.status_code == 401
    assert response.json() == {"detail": NOT_LOGGED_IN}


async def test_tampered_session_cookie_is_rejected(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    await login(client, sessionmaker, EMAIL, EMAIL)
    token = client.cookies[SESSION_COOKIE]
    client.cookies.set(SESSION_COOKIE, token[:-2] + ("AA" if token[-2:] != "AA" else "BB"))

    assert (await client.get("/api/auth/me")).status_code == 401


async def test_expired_session_is_rejected(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    body = (await login(client, sessionmaker, EMAIL, EMAIL)).json()
    user = await load_user(sessionmaker, body["id"])
    settings = make_settings()
    issued_at = datetime.now(UTC) - timedelta(days=settings.session_lifetime_days + 1)
    expired_token, _ = issue_session(user, settings, issued_at)

    client.cookies.set(SESSION_COOKIE, expired_token)

    assert (await client.get("/api/auth/me")).status_code == 401


async def test_me_returns_the_logged_in_customer(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    login_response = await login(client, sessionmaker, PHONE_INPUT, PHONE)

    response = await client.get("/api/auth/me")

    assert response.status_code == 200
    assert response.json() == login_response.json()


async def test_saving_the_full_name_requires_csrf(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    await login(client, sessionmaker, EMAIL, EMAIL)

    without = await client.patch("/api/auth/me", json={"full_name": "דנה לוי"})
    wrong = await client.patch(
        "/api/auth/me", json={"full_name": "דנה לוי"}, headers={CSRF_HEADER: "nope"}
    )

    assert without.status_code == wrong.status_code == 403
    assert (await client.get("/api/auth/me")).json()["full_name"] is None


async def test_saving_the_full_name(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    await login(client, sessionmaker, EMAIL, EMAIL)

    response = await client.patch(
        "/api/auth/me", json={"full_name": "  דנה   לוי "}, headers=csrf_headers(client)
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "דנה לוי"
    user = await load_user(sessionmaker, response.json()["id"])
    assert user.full_name == "דנה לוי"


@pytest.mark.parametrize("name", ["", "   ", "ד", "א" * 121, "דנה\x00לוי"])
async def test_invalid_full_name_is_rejected(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession], name: str
) -> None:
    await login(client, sessionmaker, EMAIL, EMAIL)

    response = await client.patch(
        "/api/auth/me", json={"full_name": name}, headers=csrf_headers(client)
    )

    assert response.status_code == 422


async def test_logout_requires_csrf(
    client: httpx.AsyncClient, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    await login(client, sessionmaker, EMAIL, EMAIL)

    assert (await client.post("/api/auth/logout")).status_code == 403
    assert (await client.get("/api/auth/me")).status_code == 200


async def test_logout_ends_the_session_everywhere(
    client_factory: ClientFactory, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    async with client_factory() as laptop, client_factory() as phone:
        await login(laptop, sessionmaker, EMAIL, EMAIL)
        await login(phone, sessionmaker, EMAIL, EMAIL)
        stolen_token = laptop.cookies[SESSION_COOKIE]

        response = await laptop.post("/api/auth/logout", headers=csrf_headers(laptop))

        assert response.status_code == 204
        assert SESSION_COOKIE not in laptop.cookies
        assert CSRF_COOKIE not in laptop.cookies
        assert (await laptop.get("/api/auth/me")).status_code == 401
        assert (await phone.get("/api/auth/me")).status_code == 401
        laptop.cookies.set(SESSION_COOKIE, stolen_token)
        assert (await laptop.get("/api/auth/me")).status_code == 401

        # A new login works and starts a fresh session. Clear the hand-set cookie first: it has
        # no domain, so the jar would keep it next to the new one and send both.
        laptop.cookies.clear()
        await login(laptop, sessionmaker, EMAIL, EMAIL)
        assert (await laptop.get("/api/auth/me")).status_code == 200


async def test_logout_when_logged_out_is_harmless(client: httpx.AsyncClient) -> None:
    assert (await client.post("/api/auth/logout")).status_code == 204

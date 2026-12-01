"""Developer Header
HE: בדיקות לנקודות הקצה הציבוריות של עמוד הבית: קטגוריות מוצגות לפי הסדר, פרטי החנות ושעות
HE: הפתיחה, ובועת המשוב (אימייל בלבד למנהלת, אימות קלט, מקור הבקשה והגבלות קצב לפי IP ולכל האתר).
HE: בודקות את GET /api/categories, GET /api/store ו-POST /api/feedback.
EN: Tests for the public home page endpoints: visible categories in order, store details and
EN: opening hours, and the feedback bubble (email only to the admin, input validation, request
EN: origin, and per-IP and site-wide rate limits).
EN: Tests GET /api/categories, GET /api/store and POST /api/feedback.
"""

from decimal import Decimal

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.feedback import (
    GUEST_SENDER,
    INVALID_CONTACT,
    INVALID_MESSAGE,
    MESSAGE_MAX_LENGTH,
    NO_CONTACT,
    THANK_YOU,
)
from app.api.store import STORE_NOT_CONFIGURED
from app.domain.enums import Channel, NotificationStatus, NotificationType
from app.models.catalog import Category
from app.models.notifications import NotificationLog, NotificationOutbox
from app.models.settings import STORE_SETTINGS_ID, StoreSettings
from tests.conftest import ClientFactory
from tests.test_customer_auth import login

ADMIN_EMAIL = "admin@example.com"


async def feedback_rows(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> list[NotificationOutbox]:
    async with sessionmaker() as db_session:
        rows = await db_session.scalars(
            select(NotificationOutbox)
            .where(NotificationOutbox.template == NotificationType.FEEDBACK)
            .order_by(NotificationOutbox.id)
        )
        return list(rows)


async def send(client: httpx.AsyncClient, **body: object) -> httpx.Response:
    return await client.post("/api/feedback", json={"message": "הכפתור לא עובד", **body})


# ----- Categories ---------------------------------------------------------------------------


async def test_categories_lists_visible_ones_in_display_order(
    client: httpx.AsyncClient, session: AsyncSession
) -> None:
    session.add_all(
        [
            Category(name="בדיקה ב", display_order=2),
            Category(name="בדיקה א", display_order=1, image_url="https://img.example/a.webp"),
            Category(name="בדיקה מוסתרת", display_order=0, is_visible=False),
        ]
    )
    await session.commit()

    response = await client.get("/api/categories")

    assert response.status_code == 200
    names = [c["name"] for c in response.json() if c["name"].startswith("בדיקה")]
    assert names == ["בדיקה א", "בדיקה ב"]
    first = next(c for c in response.json() if c["name"] == "בדיקה א")
    assert set(first) == {"id", "name", "image_url"}
    assert first["image_url"] == "https://img.example/a.webp"


# ----- Store details ------------------------------------------------------------------------


async def test_store_details_without_settings_row_is_404(
    client: httpx.AsyncClient, session: AsyncSession
) -> None:
    existing = await session.get(StoreSettings, STORE_SETTINGS_ID)
    if existing is not None:
        await session.delete(existing)
        await session.commit()

    response = await client.get("/api/store")

    assert response.status_code == 404
    assert response.json()["detail"] == STORE_NOT_CONFIGURED


async def test_store_details_and_hours_without_shipping_fee(
    client: httpx.AsyncClient, session: AsyncSession
) -> None:
    existing = await session.get(StoreSettings, STORE_SETTINGS_ID)
    if existing is not None:
        await session.delete(existing)
        await session.flush()
    session.add(
        StoreSettings(
            id=STORE_SETTINGS_ID,
            flat_shipping_fee=Decimal("25.00"),
            opening_hours={
                "sun": [{"open": "09:00", "close": "19:00"}],
                "fri": [{"open": "08:30", "close": "13:30"}, {"open": "bad", "close": "x"}],
                "mon": "not a list",
            },
            store_name="בית הבלונים",
            store_phone="03-5555555",
            store_address="רחוב הבלונים 1",
        )
    )
    await session.commit()

    response = await client.get("/api/store")

    assert response.status_code == 200
    body = response.json()
    assert "flat_shipping_fee" not in body
    assert (body["name"], body["phone"], body["address"]) == (
        "בית הבלונים",
        "03-5555555",
        "רחוב הבלונים 1",
    )
    days = {d["day"]: d["ranges"] for d in body["opening_hours"]}
    assert [d["day"] for d in body["opening_hours"]] == [
        "sun",
        "mon",
        "tue",
        "wed",
        "thu",
        "fri",
        "sat",
    ]
    assert days["sun"] == [{"open": "09:00", "close": "19:00"}]
    assert days["fri"] == [{"open": "08:30", "close": "13:30"}]
    assert days["mon"] == [] and days["sat"] == []


# ----- Feedback -----------------------------------------------------------------------------


async def test_guest_feedback_goes_to_admin_email_only(
    client_factory: ClientFactory, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    async with client_factory(
        admin_email=ADMIN_EMAIL, admin_whatsapp_phone="+972509999999"
    ) as client:
        response = await send(
            client,
            message="  שורה ראשונה  \r\n\r\n\r\n\r\nשורה\tשנייה\x00 ",
            contact="054-123 4567",
            page="/category/3?x=1",
        )

    assert response.status_code == 202
    assert response.json() == {"message": THANK_YOU}
    rows = await feedback_rows(sessionmaker)
    assert len(rows) == 1
    row = rows[0]
    assert (row.channel, row.address, row.user_id) == (Channel.EMAIL, ADMIN_EMAIL, None)
    assert row.params == {
        "message": "שורה ראשונה\n\nשורה שנייה",
        "contact": "+972541234567",
        "page": "/category/3?x=1",
        "sender": GUEST_SENDER,
    }


async def test_feedback_without_contact_and_with_foreign_page(
    client_factory: ClientFactory, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    async with client_factory(admin_email=ADMIN_EMAIL) as client:
        response = await send(client, contact="  ", page="https://evil.example/")
        assert response.status_code == 202
        response = await send(client, page="//evil.example/path")
        assert response.status_code == 202

    rows = await feedback_rows(sessionmaker)
    assert [r.params["contact"] for r in rows if r.params] == [NO_CONTACT, NO_CONTACT]
    assert [r.params["page"] for r in rows if r.params] == ["/", "/"]


async def test_logged_in_feedback_names_the_customer(
    client_factory: ClientFactory, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    async with client_factory(admin_email=ADMIN_EMAIL) as client:
        user = (await login(client, sessionmaker, "dana@example.com", "dana@example.com")).json()
        assert (await send(client)).status_code == 202

    rows = await feedback_rows(sessionmaker)
    assert rows[-1].params is not None
    assert rows[-1].params["sender"] == f"לקוח/ה רשום/ה #{user['id']}"


async def test_feedback_without_admin_email_is_logged_not_queued(
    client_factory: ClientFactory, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    async with client_factory(admin_email="", admin_whatsapp_phone="+972509999999") as client:
        response = await send(client)

    assert response.status_code == 202
    assert await feedback_rows(sessionmaker) == []
    async with sessionmaker() as db_session:
        log = await db_session.scalar(
            select(NotificationLog).where(NotificationLog.template == NotificationType.FEEDBACK)
        )
    assert log is not None
    assert (log.channel, log.status) == (Channel.EMAIL, NotificationStatus.FAILED)


@pytest.mark.parametrize("message", ["", "   ", "א", "\x00\x01", "א" * (MESSAGE_MAX_LENGTH + 1)])
async def test_feedback_message_is_validated(
    client_factory: ClientFactory,
    sessionmaker: async_sessionmaker[AsyncSession],
    message: str,
) -> None:
    async with client_factory(admin_email=ADMIN_EMAIL) as client:
        response = await send(client, message=message)

    assert response.status_code == 422
    assert response.json()["detail"] == INVALID_MESSAGE
    assert await feedback_rows(sessionmaker) == []


async def test_feedback_message_at_the_limit_is_accepted(
    client_factory: ClientFactory,
) -> None:
    async with client_factory(admin_email=ADMIN_EMAIL) as client:
        response = await send(client, message="א" * MESSAGE_MAX_LENGTH)
    assert response.status_code == 202


@pytest.mark.parametrize("contact", ["03-1234567", "not-an-email", "a@b"])
async def test_feedback_contact_is_validated(client_factory: ClientFactory, contact: str) -> None:
    async with client_factory(admin_email=ADMIN_EMAIL) as client:
        response = await send(client, contact=contact)

    assert response.status_code == 422
    assert response.json()["detail"] == INVALID_CONTACT


async def test_feedback_from_a_foreign_origin_is_rejected(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/feedback", json={"message": "שלום"}, headers={"Origin": "https://evil.example"}
    )
    assert response.status_code == 403


async def test_feedback_must_be_json(client: httpx.AsyncClient) -> None:
    response = await client.post("/api/feedback", data={"message": "שלום"})
    assert response.status_code == 415


async def test_feedback_is_limited_per_ip(
    client_factory: ClientFactory, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    async with client_factory(
        ip="198.51.100.1", admin_email=ADMIN_EMAIL, feedback_max_per_ip_per_hour=2
    ) as client:
        assert (await send(client)).status_code == 202
        assert (await send(client)).status_code == 202
        blocked = await send(client)

    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    assert len(await feedback_rows(sessionmaker)) == 2


async def test_rejected_feedback_does_not_use_the_ip_quota(client_factory: ClientFactory) -> None:
    async with client_factory(admin_email=ADMIN_EMAIL, feedback_max_per_ip_per_hour=1) as client:
        assert (await send(client, message="")).status_code == 422
        assert (await send(client)).status_code == 202


async def test_feedback_is_limited_site_wide(
    client_factory: ClientFactory, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    for ip in ("198.51.100.1", "198.51.100.2"):
        async with client_factory(ip=ip, admin_email=ADMIN_EMAIL, feedback_max_per_hour=2) as c:
            assert (await send(c)).status_code == 202

    async with client_factory(
        ip="198.51.100.3", admin_email=ADMIN_EMAIL, feedback_max_per_hour=2
    ) as client:
        assert (await send(client)).status_code == 429
    assert len(await feedback_rows(sessionmaker)) == 2

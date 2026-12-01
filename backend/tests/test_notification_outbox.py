"""Developer Header
HE: בדיקות לשירות ההתראות ולעובד הרקע מול מסד הבדיקות: שמירה בתיבת היוצאים לפי ערוץ, שליחה, ניסיונות
HE: חוזרים בהשהיה, ויתור אחרי המקסימום, רישום כל ניסיון ביומן, מחיקת הפרמטרים ושליחה אחרי הפעלה
HE: מחדש.
HE: בודקות את app/notifications/service.py ו-worker.py עם ספקים מדומים; אין נקודות קצה.
EN: Tests for the notification service and worker against the test database: outbox rows per
EN: channel, sending, retries with backoff, giving up after the limit, one log row per attempt,
EN: clearing params, and delivery after a restart. Tests app/notifications/service.py and
EN: worker.py with fake providers; no endpoints.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.timezone import STORE_TZ
from app.domain.enums import (
    Channel,
    DeliveryType,
    IdentifierType,
    MessageSender,
    NotificationStatus,
    NotificationType,
)
from app.domain.order_status import OrderStatus
from app.models.notifications import NotificationLog, NotificationOutbox
from app.models.orders import Order
from app.models.users import User
from app.notifications.channels import Recipient
from app.notifications.providers.base import Providers
from app.notifications.providers.fake import FakeEmailProvider, FakeWhatsAppProvider
from app.notifications.service import NotificationService
from app.notifications.templates import SAMPLE_PARAMS
from app.notifications.worker import INTERRUPTED_ERROR, NotificationWorker

ADMIN_EMAIL = "admin@example.com"
ADMIN_PHONE = "+972509999999"


class FakeClock:
    def __init__(self) -> None:
        # Starts a minute after the real clock: enqueue() stamps next_attempt_at with the real
        # time, so a fixed date makes every new row "not due" once that date has passed.
        self.now = datetime.now(UTC).replace(microsecond=0) + timedelta(minutes=1)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "admin_email": ADMIN_EMAIL,
        "admin_whatsapp_phone": ADMIN_PHONE,
        "notification_max_attempts": 3,
        "notification_retry_base_seconds": 10,
        "notification_lease_seconds": 60,
        "notification_poll_seconds": 0.05,
        "notification_batch_size": 20,
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def email() -> FakeEmailProvider:
    return FakeEmailProvider()


@pytest.fixture
def whatsapp() -> FakeWhatsAppProvider:
    return FakeWhatsAppProvider()


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def worker(
    sessionmaker: async_sessionmaker[AsyncSession],
    email: FakeEmailProvider,
    whatsapp: FakeWhatsAppProvider,
    settings: Settings,
    clock: FakeClock,
) -> NotificationWorker:
    return NotificationWorker(sessionmaker, Providers(email, whatsapp), settings, clock)


async def make_order(session: AsyncSession, user: User, **overrides: object) -> Order:
    session.add(user)
    await session.flush()
    order = Order(
        user_id=user.id,
        delivery_type=DeliveryType.DELIVERY,
        shipping_address="רחוב הבלונים 1",
        requested_datetime=datetime(2026, 12, 31, 18, 0, tzinfo=STORE_TZ),
        shipping_fee_snapshot=Decimal("20.00"),
        total_amount=Decimal("128"),
        customer_name_snapshot="דנה כהן",
        contact_phone="+972501111111",
        terms_accepted_at=datetime.now(UTC),
    )
    for key, value in overrides.items():
        setattr(order, key, value)
    session.add(order)
    await session.flush()
    return order


def phone_user() -> User:
    return User(whatsapp_phone="+972501234567", preferred_channel=Channel.WHATSAPP)


def email_user() -> User:
    return User(email="dana@example.com", preferred_channel=Channel.EMAIL)


async def outbox_rows(session: AsyncSession) -> list[NotificationOutbox]:
    # populate_existing reloads rows the worker changed through its own sessions.
    query = (
        select(NotificationOutbox)
        .order_by(NotificationOutbox.id)
        .execution_options(populate_existing=True)
    )
    return list(await session.scalars(query))


async def log_rows(session: AsyncSession) -> list[NotificationLog]:
    return list(await session.scalars(select(NotificationLog).order_by(NotificationLog.id)))


# ----- Service: what gets queued ----------------------------------------------------------


async def test_login_code_is_queued_on_identifier_channel(
    session: AsyncSession, settings: Settings
) -> None:
    service = NotificationService(session, settings)
    await service.send_login_code("+972501234567", IdentifierType.PHONE, "111222")
    await service.send_login_code("a@example.com", IdentifierType.EMAIL, "333444")

    rows = await outbox_rows(session)
    assert [(r.channel, r.address, r.template) for r in rows] == [
        (Channel.WHATSAPP, "+972501234567", NotificationType.LOGIN_CODE),
        (Channel.EMAIL, "a@example.com", NotificationType.LOGIN_CODE),
    ]
    assert rows[0].params == {"code": "111222", "minutes": "10"}
    assert all(r.status is NotificationStatus.PENDING and r.user_id is None for r in rows)


async def test_new_order_goes_to_admin_on_both_channels(
    session: AsyncSession, settings: Settings
) -> None:
    order = await make_order(session, email_user())
    await NotificationService(session, settings).notify_new_order(order)

    rows = await outbox_rows(session)
    assert {(r.channel, r.address) for r in rows} == {
        (Channel.WHATSAPP, ADMIN_PHONE),
        (Channel.EMAIL, ADMIN_EMAIL),
    }
    assert rows[0].params == {
        "order_id": str(order.id),
        "customer_name": "דנה כהן",
        "delivery_type": "משלוח",
        "requested_datetime": "31/12/2026 18:00",
        "total": "₪128.00",
    }


@pytest.mark.parametrize(
    ("user_factory", "channel"),
    [(phone_user, Channel.WHATSAPP), (email_user, Channel.EMAIL)],
)
async def test_customer_notifications_use_login_channel_only(
    session: AsyncSession,
    settings: Settings,
    user_factory: type[User],
    channel: Channel,
) -> None:
    order = await make_order(session, user_factory())
    service = NotificationService(session, settings)
    order.status = OrderStatus.CANCELLED
    await service.notify_status_changed(order)
    await service.notify_chat_message(order, MessageSender.ADMIN)

    rows = await outbox_rows(session)
    assert [(r.channel, r.template) for r in rows] == [
        (channel, NotificationType.ORDER_STATUS_CHANGED),
        (channel, NotificationType.CHAT_MESSAGE_TO_CUSTOMER),
    ]
    assert all(r.user_id == order.user_id for r in rows)
    assert rows[0].params == {"order_id": str(order.id), "status": "בוטלה"}


async def test_approval_sends_payment_message_not_generic_status(
    session: AsyncSession, settings: Settings
) -> None:
    order = await make_order(
        session,
        phone_user(),
        status=OrderStatus.APPROVED_AWAITING_PAYMENT,
        payment_info="https://bit.example/pay",
    )
    await NotificationService(session, settings).notify_status_changed(order)

    rows = await outbox_rows(session)
    assert [(r.template, r.params) for r in rows] == [
        (
            NotificationType.ORDER_APPROVED,
            {"order_id": str(order.id), "payment_info": "https://bit.example/pay"},
        )
    ]


async def test_approval_without_payment_info_is_refused(
    session: AsyncSession, settings: Settings
) -> None:
    order = await make_order(session, phone_user(), status=OrderStatus.APPROVED_AWAITING_PAYMENT)
    with pytest.raises(ValueError):
        await NotificationService(session, settings).notify_status_changed(order)


async def test_customer_chat_message_and_payment_go_to_admin(
    session: AsyncSession, settings: Settings
) -> None:
    order = await make_order(session, email_user())
    service = NotificationService(session, settings)
    await service.notify_chat_message(order, MessageSender.CUSTOMER)
    await service.notify_payment_received(order)

    rows = await outbox_rows(session)
    assert sorted((r.template.value, r.channel.value) for r in rows) == [
        ("chat_message_to_admin", "email"),
        ("chat_message_to_admin", "whatsapp"),
        ("payment_received", "email"),
        ("payment_received", "whatsapp"),
    ]
    assert all(r.user_id is None for r in rows)


async def test_missing_admin_address_is_logged_not_raised(session: AsyncSession) -> None:
    order = await make_order(session, email_user())
    settings = make_settings(admin_whatsapp_phone="")
    await NotificationService(session, settings).notify_new_order(order)
    await session.flush()

    rows = await outbox_rows(session)
    assert [(r.channel, r.address) for r in rows] == [(Channel.EMAIL, ADMIN_EMAIL)]
    logs = await log_rows(session)
    assert [(log.channel, log.status) for log in logs] == [
        (Channel.WHATSAPP, NotificationStatus.FAILED)
    ]
    assert logs[0].error is not None and "ADMIN_WHATSAPP_PHONE" in logs[0].error


async def test_enqueue_rejects_missing_params(session: AsyncSession, settings: Settings) -> None:
    service = NotificationService(session, settings)
    with pytest.raises(ValueError):
        await service.enqueue(
            Recipient(Channel.EMAIL, "a@example.com"), NotificationType.LOGIN_CODE, {"code": "1"}
        )


async def test_rolled_back_notification_is_never_sent(
    sessionmaker: async_sessionmaker[AsyncSession],
    session: AsyncSession,
    settings: Settings,
    worker: NotificationWorker,
    email: FakeEmailProvider,
) -> None:
    async with sessionmaker() as request_session:
        service = NotificationService(request_session, settings)
        await service.send_login_code("a@example.com", IdentifierType.EMAIL, "123456")
        await request_session.rollback()

    assert await worker.run_once() == 0
    assert email.sent == []
    assert await outbox_rows(session) == []


# ----- Worker: delivery, retries, logging -------------------------------------------------


async def queue_login_code(
    session: AsyncSession, settings: Settings, identifier: str = "a@example.com"
) -> NotificationOutbox:
    identifier_type = IdentifierType.EMAIL if "@" in identifier else IdentifierType.PHONE
    await NotificationService(session, settings).send_login_code(
        identifier, identifier_type, "654321"
    )
    await session.commit()
    (row,) = [r for r in await outbox_rows(session) if r.address == identifier]
    return row


async def test_worker_sends_and_logs_success(
    session: AsyncSession,
    settings: Settings,
    worker: NotificationWorker,
    email: FakeEmailProvider,
    whatsapp: FakeWhatsAppProvider,
    clock: FakeClock,
) -> None:
    await queue_login_code(session, settings, "a@example.com")
    await queue_login_code(session, settings, "+972501234567")

    assert await worker.run_once() == 2

    assert [(m.to, m.message.subject) for m in email.sent] == [
        ("a@example.com", "קוד הכניסה שלך לבית הבלונים")
    ]
    assert "654321" in email.sent[0].message.text
    assert [(m.to, m.message.template_name, m.message.params) for m in whatsapp.sent] == [
        ("+972501234567", "login_code", ("654321", "10"))
    ]
    rows = await outbox_rows(session)
    assert all(r.status is NotificationStatus.SENT for r in rows)
    assert all(r.attempts == 1 and r.sent_at == clock.now and r.locked_until is None for r in rows)
    logs = await log_rows(session)
    assert [(log.outbox_id, log.status) for log in logs] == [
        (rows[0].id, NotificationStatus.SENT),
        (rows[1].id, NotificationStatus.SENT),
    ]
    # Nothing left to do.
    assert await worker.run_once() == 0


async def test_params_are_cleared_once_final(
    session: AsyncSession, settings: Settings, worker: NotificationWorker
) -> None:
    row = await queue_login_code(session, settings)
    assert row.params == {"code": "654321", "minutes": "10"}

    await worker.run_once()

    (row,) = await outbox_rows(session)
    assert row.status is NotificationStatus.SENT
    assert row.params is None


async def test_retry_with_backoff_then_success(
    session: AsyncSession,
    settings: Settings,
    worker: NotificationWorker,
    email: FakeEmailProvider,
    clock: FakeClock,
) -> None:
    email.fail_times = 1
    await queue_login_code(session, settings)

    await worker.run_once()
    (row,) = await outbox_rows(session)
    assert row.status is NotificationStatus.PENDING
    assert row.attempts == 1
    assert row.next_attempt_at == clock.now + timedelta(seconds=10)
    assert row.last_error is not None and "fake provider failure" in row.last_error
    assert row.params is not None  # Still needed for the retry.

    # Not due yet.
    clock.advance(9)
    assert await worker.run_once() == 0

    clock.advance(1)
    assert await worker.run_once() == 1
    (row,) = await outbox_rows(session)
    assert row.status is NotificationStatus.SENT
    assert row.attempts == 2
    assert row.last_error is None
    assert len(email.sent) == 1
    logs = await log_rows(session)
    assert [log.status for log in logs] == [NotificationStatus.FAILED, NotificationStatus.SENT]
    assert all(log.outbox_id == row.id for log in logs)


async def test_backoff_doubles_and_gives_up_after_max_attempts(
    session: AsyncSession,
    settings: Settings,
    worker: NotificationWorker,
    email: FakeEmailProvider,
    clock: FakeClock,
) -> None:
    email.fail_times = 100
    await queue_login_code(session, settings)

    delays = []
    for _ in range(3):
        assert await worker.run_once() == 1
        (row,) = await outbox_rows(session)
        if row.status is NotificationStatus.PENDING:
            delays.append((row.next_attempt_at - clock.now).total_seconds())
            clock.advance(3600)

    assert delays == [10, 20]
    (row,) = await outbox_rows(session)
    assert row.status is NotificationStatus.FAILED
    assert row.attempts == 3
    assert row.params is None
    assert email.calls == 3
    # Exhausted: never picked up again.
    clock.advance(3600)
    assert await worker.run_once() == 0
    logs = await log_rows(session)
    assert [log.status for log in logs] == [NotificationStatus.FAILED] * 3


async def test_unrenderable_row_fails_without_retry(
    session: AsyncSession, worker: NotificationWorker, email: FakeEmailProvider, clock: FakeClock
) -> None:
    session.add(
        NotificationOutbox(
            channel=Channel.EMAIL,
            address="a@example.com",
            template=NotificationType.ORDER_APPROVED,
            params={"order_id": "1"},
            next_attempt_at=clock.now,
        )
    )
    await session.commit()

    await worker.run_once()

    (row,) = await outbox_rows(session)
    assert row.status is NotificationStatus.FAILED
    assert row.attempts == 1
    assert email.calls == 0


# ----- Worker: restarts and crashes -------------------------------------------------------


async def test_pending_rows_are_sent_after_restart(
    sessionmaker: async_sessionmaker[AsyncSession],
    session: AsyncSession,
    settings: Settings,
) -> None:
    """Rows queued while no worker runs (e.g. the server restarted) go out when one starts."""
    first_email = FakeEmailProvider()
    first = NotificationWorker(
        sessionmaker, Providers(first_email, FakeWhatsAppProvider()), settings
    )
    first.start()
    await first.stop()

    # Queued while the server is "down".
    await queue_login_code(session, settings)

    # A new process: new worker, new providers, real clock and real loop.
    second_email = FakeEmailProvider()
    second = NotificationWorker(
        sessionmaker, Providers(second_email, FakeWhatsAppProvider()), settings
    )
    second.start()
    try:
        await second_email.wait_for(1)
    finally:
        await second.stop()

    assert first_email.sent == []
    assert [m.to for m in second_email.sent] == ["a@example.com"]
    (row,) = await outbox_rows(session)
    assert row.status is NotificationStatus.SENT


async def test_running_worker_is_woken_by_commit(
    sessionmaker: async_sessionmaker[AsyncSession],
    session: AsyncSession,
) -> None:
    # Polling is slow, so only the wake-up after commit can deliver within the timeout.
    settings = make_settings(notification_poll_seconds=60)
    email = FakeEmailProvider()
    worker = NotificationWorker(sessionmaker, Providers(email, FakeWhatsAppProvider()), settings)
    worker.start()
    try:
        # Let the first (empty) pass finish: the test shares one connection with the worker.
        await asyncio.sleep(0.3)
        await queue_login_code(session, settings)
        await email.wait_for(1, timeout=3)
    finally:
        await worker.stop()
    assert len(email.sent) == 1


async def test_row_with_expired_lease_is_picked_up_again(
    session: AsyncSession,
    settings: Settings,
    worker: NotificationWorker,
    email: FakeEmailProvider,
    clock: FakeClock,
) -> None:
    row = await queue_login_code(session, settings)
    # A worker claimed it and then the process died before reporting back.
    row.attempts = 1
    row.locked_until = clock.now + timedelta(seconds=60)
    await session.commit()

    assert await worker.run_once() == 0  # Still leased.

    clock.advance(61)
    assert await worker.run_once() == 1
    (row,) = await outbox_rows(session)
    assert row.status is NotificationStatus.SENT
    assert row.attempts == 2
    assert len(email.sent) == 1


async def test_crash_during_last_attempt_ends_as_failed(
    session: AsyncSession,
    settings: Settings,
    worker: NotificationWorker,
    email: FakeEmailProvider,
    clock: FakeClock,
) -> None:
    row = await queue_login_code(session, settings)
    row.attempts = settings.notification_max_attempts
    row.locked_until = clock.now - timedelta(seconds=1)
    await session.commit()

    assert await worker.run_once() == 1

    (row,) = await outbox_rows(session)
    assert row.status is NotificationStatus.FAILED
    assert row.attempts == settings.notification_max_attempts
    assert row.last_error == INTERRUPTED_ERROR
    assert row.params is None
    assert email.calls == 0
    (log,) = await log_rows(session)
    assert log.status is NotificationStatus.FAILED


async def test_sample_params_cover_every_type() -> None:
    assert set(SAMPLE_PARAMS) == set(NotificationType)

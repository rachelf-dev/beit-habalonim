"""Developer Header
HE: עובד הרקע של ההתראות: לולאת asyncio שרצה בתוך תהליך FastAPI, תופסת שורות ממתינות מתיבת היוצאים
HE: (FOR UPDATE SKIP LOCKED עם חכירה), שולחת אותן, מנסה שוב בהשהיה הולכת וגדלה ורושמת כל ניסיון
HE: ביומן.
HE: מופעל ונעצר ב-lifespan של app/main.py ומפקודת הבדיקה; אין לו נקודות קצה.
EN: Notification background worker: an asyncio loop inside the FastAPI process that claims due
EN: outbox rows (FOR UPDATE SKIP LOCKED with a lease), sends them, retries with exponential backoff
EN: and logs every attempt. Started and stopped by the lifespan in app/main.py and by the
EN: test-send command; no endpoints.
"""

import asyncio
import contextlib
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.domain.enums import Channel, NotificationStatus, NotificationType
from app.models.notifications import NotificationLog, NotificationOutbox
from app.notifications.providers.base import Providers
from app.notifications.templates import TemplateError, render_email, render_whatsapp

logger = logging.getLogger(__name__)

Clock = Callable[[], datetime]
MAX_ERROR_LENGTH = 1000
INTERRUPTED_ERROR = "Interrupted during the last allowed attempt (lease expired)"


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class _Claimed:
    id: int
    user_id: int | None
    channel: Channel
    address: str
    template: str
    params: dict[str, str]
    attempts: int  # Including the attempt being made now.
    # Every allowed attempt was already used by a claim that never reported back (crash).
    exhausted: bool = False


class NotificationWorker:
    def __init__(
        self,
        sessionmaker: async_sessionmaker[AsyncSession],
        providers: Providers,
        settings: Settings,
        clock: Clock = utc_now,
    ) -> None:
        self._sessionmaker = sessionmaker
        self._providers = providers
        self._settings = settings
        self._clock = clock
        self._wake = asyncio.Event()
        self._stopping = False
        self._task: asyncio.Task[None] | None = None

    # ----- Lifecycle ----------------------------------------------------------------------

    def start(self) -> None:
        global _active_worker
        if self._task is not None:
            return
        self._stopping = False
        self._task = asyncio.create_task(self._run(), name="notification-worker")
        _active_worker = self

    async def stop(self, timeout: float = 10.0) -> None:
        global _active_worker
        if _active_worker is self:
            _active_worker = None
        task, self._task = self._task, None
        if task is None:
            return
        self._stopping = True
        self._wake.set()
        try:
            await asyncio.wait_for(task, timeout)
        except TimeoutError:
            # A send that hangs past the timeout is abandoned; its lease expires and it is retried.
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    def wake(self) -> None:
        self._wake.set()

    async def _run(self) -> None:
        while not self._stopping:
            processed = 0
            try:
                processed = await self.run_once()
            except Exception:
                logger.exception("Notification worker iteration failed")
            if self._stopping:
                break
            if processed >= self._settings.notification_batch_size:
                continue  # More may be waiting.
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._wake.wait(), self._settings.notification_poll_seconds)
            self._wake.clear()

    # ----- One pass -----------------------------------------------------------------------

    async def run_once(self) -> int:
        """Claim and process one batch of due rows. Returns how many were processed."""
        claimed = await self._claim()
        for row in claimed:
            await self._process(row)
        return len(claimed)

    async def _claim(self) -> list[_Claimed]:
        now = self._clock()
        lease_until = now + timedelta(seconds=self._settings.notification_lease_seconds)
        async with self._sessionmaker() as session, session.begin():
            rows = (
                await session.scalars(
                    select(NotificationOutbox)
                    .where(
                        NotificationOutbox.status == NotificationStatus.PENDING,
                        NotificationOutbox.next_attempt_at <= now,
                        or_(
                            NotificationOutbox.locked_until.is_(None),
                            NotificationOutbox.locked_until <= now,
                        ),
                    )
                    .order_by(NotificationOutbox.next_attempt_at, NotificationOutbox.id)
                    .limit(self._settings.notification_batch_size)
                    .with_for_update(skip_locked=True)
                )
            ).all()
            claimed: list[_Claimed] = []
            for row in rows:
                exhausted = row.attempts >= self._settings.notification_max_attempts
                if not exhausted:
                    # Counted at claim time, so a crash in the middle of a send still uses one.
                    row.attempts += 1
                row.locked_until = lease_until
                claimed.append(
                    _Claimed(
                        id=row.id,
                        user_id=row.user_id,
                        channel=row.channel,
                        address=row.address,
                        template=row.template,
                        params=dict(row.params or {}),
                        attempts=row.attempts,
                        exhausted=exhausted,
                    )
                )
        return claimed

    async def _process(self, row: _Claimed) -> None:
        max_attempts = self._settings.notification_max_attempts
        if row.exhausted:
            await self._finish(row, error=INTERRUPTED_ERROR, retry=False)
            return
        try:
            await self._send(row)
        except TemplateError as exc:
            logger.error("Notification %s cannot be rendered: %s", row.id, exc)
            await self._finish(row, error=str(exc), retry=False)
        except Exception as exc:
            logger.warning(
                "Notification %s attempt %s/%s failed: %s", row.id, row.attempts, max_attempts, exc
            )
            await self._finish(row, error=f"{type(exc).__name__}: {exc}", retry=True)
        else:
            await self._finish(row, error=None, retry=False)

    async def _send(self, row: _Claimed) -> None:
        notification_type = NotificationType(row.template)
        if row.channel is Channel.EMAIL:
            await self._providers.email.send(
                row.address, render_email(notification_type, row.params)
            )
        else:
            await self._providers.whatsapp.send_template(
                row.address, render_whatsapp(notification_type, row.params)
            )

    def retry_delay(self, attempts: int) -> timedelta:
        """Exponential backoff: base, 2x base, 4x base, ... after attempt 1, 2, 3, ..."""
        return timedelta(
            seconds=self._settings.notification_retry_base_seconds * 2 ** (attempts - 1)
        )

    async def _finish(self, row: _Claimed, *, error: str | None, retry: bool) -> None:
        now = self._clock()
        error = error[:MAX_ERROR_LENGTH] if error else None
        will_retry = retry and row.attempts < self._settings.notification_max_attempts
        async with self._sessionmaker() as session, session.begin():
            outbox = await session.get(NotificationOutbox, row.id, with_for_update=True)
            if outbox is None:
                return
            outbox.locked_until = None
            outbox.last_error = error
            if error is None:
                outbox.status = NotificationStatus.SENT
                outbox.sent_at = now
            elif will_retry:
                outbox.next_attempt_at = now + self.retry_delay(row.attempts)
            else:
                outbox.status = NotificationStatus.FAILED
            if outbox.status is not NotificationStatus.PENDING:
                # Final: drop the parameters so login codes do not stay in the database.
                outbox.params = None
            session.add(
                NotificationLog(
                    user_id=row.user_id,
                    outbox_id=row.id,
                    channel=row.channel,
                    template=row.template,
                    status=NotificationStatus.SENT if error is None else NotificationStatus.FAILED,
                    error=error,
                )
            )


_active_worker: NotificationWorker | None = None


def wake_active_worker() -> None:
    """Wake the running worker, if any, so a just-committed notification goes out at once."""
    if _active_worker is not None:
        _active_worker.wake()

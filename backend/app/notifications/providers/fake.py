"""Developer Header
HE: ספקים מדומים לאימייל ולוואטסאפ: שומרים את ההודעות בזיכרון, כותבים אותן ללוג ויכולים להיכשל מספר
HE: פעמים שנקבע, לבדיקת ניסיונות חוזרים.
HE: משמשים בפיתוח (WHATSAPP_PROVIDER=fake) ובבדיקות; אסורים בסביבת ייצור; אין להם נקודות קצה.
EN: Fake email and WhatsApp providers: they keep messages in memory, write them to the log, and
EN: can fail a set number of times to test retries. Used in development (WHATSAPP_PROVIDER=fake)
EN: and tests; refused in production; no endpoints.
"""

import asyncio
import logging
from dataclasses import dataclass

from app.notifications.providers.base import ProviderError
from app.notifications.templates import EmailMessage, WhatsAppMessage

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SentEmail:
    to: str
    message: EmailMessage


@dataclass(frozen=True)
class SentWhatsApp:
    to: str
    message: WhatsAppMessage


class _FakeBase:
    def __init__(self, fail_times: int = 0) -> None:
        # The next `fail_times` sends raise ProviderError.
        self.fail_times = fail_times
        self.calls = 0
        self._changed = asyncio.Event()

    def _attempt(self) -> None:
        self.calls += 1
        if self.fail_times > 0:
            self.fail_times -= 1
            raise ProviderError("fake provider failure")

    def _notify(self) -> None:
        self._changed.set()

    async def wait_for(self, count: int, timeout: float = 5.0) -> None:
        """Wait until at least `count` messages were delivered (for tests)."""
        async with asyncio.timeout(timeout):
            while self.delivered_count() < count:
                self._changed.clear()
                await self._changed.wait()

    def delivered_count(self) -> int:
        raise NotImplementedError


class FakeEmailProvider(_FakeBase):
    def __init__(self, fail_times: int = 0) -> None:
        super().__init__(fail_times)
        self.sent: list[SentEmail] = []

    def delivered_count(self) -> int:
        return len(self.sent)

    async def send(self, to: str, message: EmailMessage) -> None:
        self._attempt()
        self.sent.append(SentEmail(to, message))
        logger.info("[fake email] to=%s subject=%s\n%s", to, message.subject, message.text)
        self._notify()


class FakeWhatsAppProvider(_FakeBase):
    def __init__(self, fail_times: int = 0) -> None:
        super().__init__(fail_times)
        self.sent: list[SentWhatsApp] = []

    def delivered_count(self) -> int:
        return len(self.sent)

    async def send_template(self, to: str, message: WhatsAppMessage) -> None:
        self._attempt()
        self.sent.append(SentWhatsApp(to, message))
        logger.info(
            "[fake whatsapp] to=%s template=%s params=%s\n%s",
            to,
            message.template_name,
            message.params,
            message.preview,
        )
        self._notify()

"""Developer Header
HE: הממשקים שכל ספק אימייל או וואטסאפ צריך לממש, כך שהחלפת ספק לא משנה את שאר המערכת.
HE: משמש את הספקים, את הבורר (factory.py) ואת עובד ההתראות; אין לו נקודות קצה.
EN: The interfaces every email or WhatsApp provider implements, so swapping a provider changes
EN: nothing else in the system. Used by the providers, factory.py and the worker; no endpoints.
"""

from dataclasses import dataclass
from typing import Protocol

from app.notifications.templates import EmailMessage, WhatsAppMessage


class ProviderError(Exception):
    """A provider could not deliver a message. The worker retries it."""


class EmailProvider(Protocol):
    async def send(self, to: str, message: EmailMessage) -> None:
        """Deliver one email or raise."""
        ...


class WhatsAppProvider(Protocol):
    async def send_template(self, to: str, message: WhatsAppMessage) -> None:
        """Deliver one approved template message to an E.164 number or raise."""
        ...


@dataclass(frozen=True)
class Providers:
    email: EmailProvider
    whatsapp: WhatsAppProvider

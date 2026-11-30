"""Developer Header
HE: בורר הספקים: יוצר את ספקי האימייל והוואטסאפ לפי EMAIL_PROVIDER ו-WHATSAPP_PROVIDER, ונכשל מיד
HE: על ערך לא מוכר או על ספק מדומה בסביבת ייצור.
HE: משמש את הפעלת עובד ההתראות (app/main.py) ואת פקודת הבדיקה; אין לו נקודות קצה.
EN: Provider factory: builds the email and WhatsApp providers from EMAIL_PROVIDER and
EN: WHATSAPP_PROVIDER, and fails fast on an unknown value or a fake provider in production.
EN: Used when the worker starts (app/main.py) and by the test-send command; no endpoints.
"""

from app.core.config import Settings
from app.notifications.providers.base import EmailProvider, Providers, WhatsAppProvider
from app.notifications.providers.fake import FakeEmailProvider, FakeWhatsAppProvider
from app.notifications.providers.smtp import SmtpEmailProvider

PRODUCTION_ENV = "production"


class ProviderConfigError(ValueError):
    pass


def _refuse_fake_in_production(settings: Settings, kind: str) -> None:
    if settings.app_env == PRODUCTION_ENV:
        raise ProviderConfigError(f"The fake {kind} provider cannot be used in production")


def build_email_provider(settings: Settings) -> EmailProvider:
    match settings.email_provider:
        case "smtp":
            return SmtpEmailProvider(settings)
        case "fake":
            _refuse_fake_in_production(settings, "email")
            return FakeEmailProvider()
        case other:
            raise ProviderConfigError(f"Unknown EMAIL_PROVIDER: {other!r}")


def build_whatsapp_provider(settings: Settings) -> WhatsAppProvider:
    # The WhatsApp Business API provider is not chosen yet (SPEC section 12). Add it here.
    match settings.whatsapp_provider:
        case "fake":
            _refuse_fake_in_production(settings, "WhatsApp")
            return FakeWhatsAppProvider()
        case other:
            raise ProviderConfigError(f"Unknown WHATSAPP_PROVIDER: {other!r}")


def build_providers(settings: Settings) -> Providers:
    return Providers(
        email=build_email_provider(settings), whatsapp=build_whatsapp_provider(settings)
    )

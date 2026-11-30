"""Developer Header
HE: ספק אימייל ב-SMTP: שולח הודעה עם גרסת טקסט וגרסת HTML מימין לשמאל. בפיתוח השליחה היא ל-Mailpit.
HE: נבחר כש-EMAIL_PROVIDER=smtp ומשמש את עובד ההתראות; אין לו נקודות קצה.
EN: SMTP email provider: sends a message with a plain-text part and an RTL HTML part. In
EN: development it sends to Mailpit. Chosen when EMAIL_PROVIDER=smtp; used by the worker; no
EN: endpoints.
"""

from email.message import EmailMessage as MimeMessage

import aiosmtplib

from app.core.config import Settings
from app.notifications.providers.base import ProviderError
from app.notifications.templates import EmailMessage

DEV_EMAIL_FROM = "Beit HaBalonim <no-reply@localhost>"


class SmtpEmailProvider:
    def __init__(self, settings: Settings) -> None:
        if not settings.email_from and settings.app_env == "production":
            raise ValueError("EMAIL_FROM must be set in production")
        self._settings = settings
        self._from = settings.email_from or DEV_EMAIL_FROM

    async def send(self, to: str, message: EmailMessage) -> None:
        settings = self._settings
        mime = MimeMessage()
        mime["From"] = self._from
        mime["To"] = to
        mime["Subject"] = message.subject
        mime.set_content(message.text)
        mime.add_alternative(message.html, subtype="html")
        try:
            await aiosmtplib.send(
                mime,
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                username=settings.smtp_user or None,
                password=settings.smtp_password or None,
                start_tls=settings.smtp_use_tls,
                timeout=settings.smtp_timeout_seconds,
            )
        except (aiosmtplib.SMTPException, OSError) as exc:
            raise ProviderError(f"SMTP send failed: {exc}") from exc

"""Developer Header
HE: בחירת ערוץ ונמען: לקוח מקבל התראות רק בערוץ שבו התחבר (וואטסאפ למספר טלפון, אימייל לכתובת מייל),
HE: והמנהלת מקבלת בשני הערוצים (ADMIN_EMAIL ו-ADMIN_WHATSAPP_PHONE).
HE: משמש את שירות ההתראות (service.py); אין לו נקודות קצה.
EN: Channel and recipient selection: a customer is notified only on the channel they logged in with
EN: (WhatsApp for a phone, email for an email address); the admin gets both (ADMIN_EMAIL and
EN: ADMIN_WHATSAPP_PHONE). Used by the notification service (service.py); no endpoints.
"""

from dataclasses import dataclass

from app.core.config import Settings
from app.domain.enums import Channel, IdentifierType
from app.models.users import User


@dataclass(frozen=True)
class Recipient:
    channel: Channel
    address: str
    user_id: int | None = None


class MissingAddressError(ValueError):
    """A recipient has no address for the channel it must use."""


def login_code_recipient(identifier: str, identifier_type: IdentifierType) -> Recipient:
    """The code goes to the identifier itself: WhatsApp for a phone, email for an email."""
    channel = Channel.WHATSAPP if identifier_type is IdentifierType.PHONE else Channel.EMAIL
    return Recipient(channel=channel, address=identifier)


def customer_recipient(user: User) -> Recipient:
    """The customer's login channel only (SPEC sections 5.5 and 7)."""
    address = user.whatsapp_phone if user.preferred_channel is Channel.WHATSAPP else user.email
    if not address:
        raise MissingAddressError(f"User {user.id} has no address for {user.preferred_channel}")
    return Recipient(channel=user.preferred_channel, address=address, user_id=user.id)


def admin_channels(settings: Settings) -> dict[Channel, str]:
    """Both admin channels, mapped to the configured address ("" when not configured)."""
    return {
        Channel.WHATSAPP: settings.admin_whatsapp_phone.strip(),
        Channel.EMAIL: settings.admin_email.strip(),
    }

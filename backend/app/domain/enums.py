"""Developer Header
HE: מודול הערכים הקבועים (Enums) של המערכת: סוג מזהה, ערוץ התראה, סוג אספקה, שולח הודעה ועוד.
HE: משמש את המודלים של מסד הנתונים ואת הלוגיקה העסקית; אין לו נקודות קצה.
EN: Shared enum values for the system: identifier type, notification channel, delivery type,
EN: message sender and more. Used by the database models and business logic; no endpoints.
"""

from enum import StrEnum


class IdentifierType(StrEnum):
    """What a customer typed in the login field."""

    EMAIL = "email"
    PHONE = "phone"


class Channel(StrEnum):
    """Notification channel. There is no SMS and no phone call."""

    EMAIL = "email"
    WHATSAPP = "whatsapp"


class DeliveryType(StrEnum):
    PICKUP = "pickup"
    DELIVERY = "delivery"


class Actor(StrEnum):
    """Who changed an order status."""

    CUSTOMER = "customer"
    ADMIN = "admin"
    SYSTEM = "system"


class MessageSender(StrEnum):
    CUSTOMER = "customer"
    ADMIN = "admin"


class NotificationStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"

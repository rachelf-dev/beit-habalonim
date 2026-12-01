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
    """Status of a notification_log attempt and of a notification_outbox row."""

    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


class NotificationType(StrEnum):
    """Every transactional message the system sends. No marketing content."""

    LOGIN_CODE = "login_code"
    NEW_ORDER = "new_order"
    ORDER_APPROVED = "order_approved"
    PAYMENT_RECEIVED = "payment_received"
    ORDER_STATUS_CHANGED = "order_status_changed"
    CHAT_MESSAGE_TO_CUSTOMER = "chat_message_to_customer"
    CHAT_MESSAGE_TO_ADMIN = "chat_message_to_admin"
    # Site feedback or a bug report from the floating bubble; to the admin by email only.
    FEEDBACK = "feedback"

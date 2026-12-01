"""Developer Header
HE: תבניות ההודעות בעברית לכל סוג התראה: אימייל (נושא, טקסט ו-HTML מימין לשמאל) ותבנית וואטסאפ
HE: מאושרת (שם, שפה ופרמטרים לפי הסדר); משוב מהאתר נשלח באימייל בלבד. כל ההודעות עסקיות, בלי תוכן
HE: שיווקי.
HE: משמש את עובד ההתראות (worker.py) ואת פקודת הבדיקה; אין לו נקודות קצה.
EN: Hebrew message templates for every notification type: email (subject, plain text and RTL HTML)
EN: and an approved WhatsApp template (name, language and ordered parameters); site feedback is
EN: email only. Transactional only.
EN: Used by the notification worker (worker.py) and the test-send command; no endpoints.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from html import escape

from app.domain.enums import NotificationType

STORE_NAME_HE = "בית הבלונים"
WHATSAPP_LANGUAGE = "he"


@dataclass(frozen=True)
class EmailMessage:
    subject: str
    text: str
    html: str


@dataclass(frozen=True)
class WhatsAppMessage:
    """An approved WhatsApp Business template: name, language and positional parameters."""

    template_name: str
    language: str
    params: tuple[str, ...]
    # The same text the approved template shows, for logs and the fake provider.
    preview: str


class TemplateError(ValueError):
    """A template cannot be rendered (unknown type or missing parameter). Never retried."""


@dataclass(frozen=True)
class _Template:
    # Parameter names, in the order the approved WhatsApp template expects them.
    params: tuple[str, ...]
    # None for email-only types, which have no approved WhatsApp template.
    whatsapp_name: str | None
    subject: Callable[[Mapping[str, str]], str]
    # Body lines; shared by email and the WhatsApp preview.
    lines: Callable[[Mapping[str, str]], tuple[str, ...]]


_FOOTER = f"תודה, צוות {STORE_NAME_HE}"

_TEMPLATES: Mapping[NotificationType, _Template] = {
    NotificationType.LOGIN_CODE: _Template(
        params=("code", "minutes"),
        # Must be approved in the WhatsApp "authentication" category.
        whatsapp_name="login_code",
        # No code in the subject: subjects show up in lock-screen and inbox previews.
        subject=lambda p: f"קוד הכניסה שלך ל{STORE_NAME_HE}",
        lines=lambda p: (
            f"קוד הכניסה שלך ל{STORE_NAME_HE} הוא: {p['code']}",
            f"הקוד תקף ל-{p['minutes']} דקות ולשימוש חד-פעמי.",
            "אם לא ביקשת קוד, אפשר להתעלם מההודעה.",
        ),
    ),
    NotificationType.NEW_ORDER: _Template(
        params=("order_id", "customer_name", "delivery_type", "requested_datetime", "total"),
        whatsapp_name="admin_new_order",
        subject=lambda p: f"בקשת הזמנה חדשה #{p['order_id']}",
        lines=lambda p: (
            f"התקבלה בקשת הזמנה חדשה #{p['order_id']} מאת {p['customer_name']}.",
            f"אספקה: {p['delivery_type']}, מועד מבוקש: {p['requested_datetime']}.",
            f"סכום: {p['total']}.",
            "יש לאשר, לדחות או להציע חלופה בממשק הניהול.",
        ),
    ),
    NotificationType.ORDER_APPROVED: _Template(
        params=("order_id", "payment_info"),
        whatsapp_name="order_approved",
        subject=lambda p: f"הזמנה #{p['order_id']} אושרה – ממתינה לתשלום",
        lines=lambda p: (
            f"שמחים לעדכן שההזמנה #{p['order_id']} אושרה.",
            f"לתשלום: {p['payment_info']}",
            "פרטי ההזמנה והצ'אט עם החנות נמצאים באזור האישי באתר.",
            _FOOTER,
        ),
    ),
    NotificationType.PAYMENT_RECEIVED: _Template(
        params=("order_id", "customer_name", "total"),
        whatsapp_name="admin_payment_received",
        subject=lambda p: f"התקבל תשלום להזמנה #{p['order_id']}",
        lines=lambda p: (
            f"התקבל תשלום להזמנה #{p['order_id']} מאת {p['customer_name']}.",
            f"סכום: {p['total']}. ההזמנה עברה לסטטוס שולמה – בהכנה.",
        ),
    ),
    NotificationType.ORDER_STATUS_CHANGED: _Template(
        params=("order_id", "status"),
        whatsapp_name="order_status_changed",
        subject=lambda p: f"עדכון בהזמנה #{p['order_id']}",
        lines=lambda p: (
            f"הסטטוס של הזמנה #{p['order_id']} עודכן ל: {p['status']}.",
            "פרטים נוספים באזור האישי באתר.",
            _FOOTER,
        ),
    ),
    NotificationType.CHAT_MESSAGE_TO_CUSTOMER: _Template(
        params=("order_id",),
        whatsapp_name="chat_message_customer",
        subject=lambda p: f"הודעה חדשה מהחנות בהזמנה #{p['order_id']}",
        lines=lambda p: (
            f"התקבלה הודעה חדשה מהחנות בצ'אט של הזמנה #{p['order_id']}.",
            "אפשר לקרוא ולהשיב באזור האישי באתר, בהיסטוריית ההזמנות.",
            _FOOTER,
        ),
    ),
    NotificationType.CHAT_MESSAGE_TO_ADMIN: _Template(
        params=("order_id", "customer_name"),
        whatsapp_name="admin_chat_message",
        subject=lambda p: f"הודעה חדשה מלקוח בהזמנה #{p['order_id']}",
        lines=lambda p: (
            f"{p['customer_name']} שלח/ה הודעה חדשה בצ'אט של הזמנה #{p['order_id']}.",
            "אפשר להשיב בממשק הניהול.",
        ),
    ),
    NotificationType.FEEDBACK: _Template(
        params=("message", "contact", "page", "sender"),
        whatsapp_name=None,
        subject=lambda p: f"משוב חדש מהאתר ({p['page']})",
        lines=lambda p: (
            "התקבל משוב או דיווח על תקלה מבועת המשוב באתר.",
            f"עמוד: {p['page']}",
            f"שולח: {p['sender']}",
            f"פרטי קשר לחזרה: {p['contact']}",
            "תוכן ההודעה:",
            *p["message"].splitlines(),
        ),
    ),
}

# Types sent by email only (no WhatsApp template exists for them).
EMAIL_ONLY_TYPES = frozenset(
    t for t, template in _TEMPLATES.items() if template.whatsapp_name is None
)

# Example parameters for every type, used by the test-send command and the tests.
SAMPLE_PARAMS: Mapping[NotificationType, Mapping[str, str]] = {
    NotificationType.LOGIN_CODE: {"code": "123456", "minutes": "10"},
    NotificationType.NEW_ORDER: {
        "order_id": "1001",
        "customer_name": "ישראל ישראלי",
        "delivery_type": "משלוח",
        "requested_datetime": "31/12/2026 18:00",
        "total": "₪128.00",
    },
    NotificationType.ORDER_APPROVED: {
        "order_id": "1001",
        "payment_info": "https://www.bitpay.co.il/app/me/EXAMPLE",
    },
    NotificationType.PAYMENT_RECEIVED: {
        "order_id": "1001",
        "customer_name": "ישראל ישראלי",
        "total": "₪128.00",
    },
    NotificationType.ORDER_STATUS_CHANGED: {"order_id": "1001", "status": "מוכנה לאיסוף"},
    NotificationType.CHAT_MESSAGE_TO_CUSTOMER: {"order_id": "1001"},
    NotificationType.CHAT_MESSAGE_TO_ADMIN: {"order_id": "1001", "customer_name": "ישראל ישראלי"},
    NotificationType.FEEDBACK: {
        "message": "כפתור החיפוש לא מגיב בטלפון.",
        "contact": "dana@example.com",
        "page": "/",
        "sender": "מבקר/ת שלא התחבר/ה",
    },
}


def _template(notification_type: NotificationType, params: Mapping[str, str]) -> _Template:
    template = _TEMPLATES.get(notification_type)
    if template is None:
        raise TemplateError(f"No template for {notification_type}")
    missing = [name for name in template.params if not params.get(name)]
    if missing:
        raise TemplateError(f"Template {notification_type} is missing params: {missing}")
    return template


def required_params(notification_type: NotificationType) -> tuple[str, ...]:
    return _TEMPLATES[notification_type].params


def render_email(notification_type: NotificationType, params: Mapping[str, str]) -> EmailMessage:
    template = _template(notification_type, params)
    lines = template.lines(params)
    paragraphs = "".join(f'<p style="margin:0 0 12px">{escape(line)}</p>' for line in lines)
    html = (
        '<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"></head>'
        '<body style="direction:rtl;text-align:right;font-family:Arial,sans-serif;'
        # Colors mirror frontend/src/styles/tokens.scss (text primary, page background).
        f'color:#2B2D42;background:#FFFBF7;padding:16px">{paragraphs}</body></html>'
    )
    return EmailMessage(subject=template.subject(params), text="\n".join(lines), html=html)


def render_whatsapp(
    notification_type: NotificationType, params: Mapping[str, str]
) -> WhatsAppMessage:
    template = _template(notification_type, params)
    if template.whatsapp_name is None:
        raise TemplateError(f"{notification_type} is sent by email only")
    return WhatsAppMessage(
        template_name=template.whatsapp_name,
        language=WHATSAPP_LANGUAGE,
        params=tuple(params[name] for name in template.params),
        preview="\n".join(template.lines(params)),
    )

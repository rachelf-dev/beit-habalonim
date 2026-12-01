"""Developer Header
HE: נקודת הקצה של בועת המשוב: כל מבקר (גם בלי התחברות) שולח משוב או דיווח על תקלה, עם פרטי קשר
HE: לא חובה, וההודעה נשלחת למנהלת באימייל בלבד. ההודעה לא נשמרת בטבלה, ויש הגבלת קצב לפי IP
HE: ולכל האתר.
HE: POST /api/feedback; משמש את רכיב FeedbackBubble בצד הלקוח.
EN: Feedback bubble endpoint: any visitor (no login needed) sends feedback or a bug report with
EN: optional contact details, and it goes to the admin by email only. Nothing is stored in a table;
EN: limited per IP and site-wide per hour. POST /api/feedback; used by the client FeedbackBubble.
"""

import math
import re
import unicodedata
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.api.deps import (
    OptionalCustomerSessionDep,
    SessionDep,
    SettingsDep,
    client_ip,
    require_json_from_allowed_origin,
)
from app.auth.identifiers import InvalidIdentifierError, parse_identifier
from app.core.rate_limit import SlidingWindowLimiter
from app.domain.enums import NotificationType
from app.models.notifications import NotificationOutbox
from app.notifications.service import NotificationService

router = APIRouter(prefix="/api", tags=["feedback"])

MESSAGE_MIN_LENGTH = 2
MESSAGE_MAX_LENGTH = 1000
PAGE_MAX_LENGTH = 300
RATE_WINDOW = timedelta(hours=1)

INVALID_MESSAGE = f"נא לכתוב הודעה באורך {MESSAGE_MIN_LENGTH} עד {MESSAGE_MAX_LENGTH} תווים."
INVALID_CONTACT = "נא להזין מספר טלפון נייד ישראלי או כתובת מייל תקינה, או להשאיר את השדה ריק."
TOO_MANY = "נשלחו הרבה הודעות בזמן קצר. אפשר לנסות שוב בעוד {wait}."
THANK_YOU = "תודה! ההודעה הגיעה אלינו."
NO_CONTACT = "לא צוינו"
GUEST_SENDER = "מבקר/ת שלא התחבר/ה"

_PAGE = re.compile(r"^/[^\s]*$")
_EXTRA_BLANK_LINES = re.compile(r"\n{3,}")


class FeedbackIn(BaseModel):
    # Raw limits are generous; the normalized text is checked against MESSAGE_MAX_LENGTH.
    message: str = Field(max_length=4 * MESSAGE_MAX_LENGTH)
    contact: str | None = Field(default=None, max_length=320)
    page: str | None = Field(default=None, max_length=2000)


class FeedbackOut(BaseModel):
    message: str


def get_feedback_limiter(request: Request) -> SlidingWindowLimiter:
    limiter: SlidingWindowLimiter = request.app.state.feedback_limiter
    return limiter


FeedbackLimiterDep = Annotated[SlidingWindowLimiter, Depends(get_feedback_limiter)]


@router.post(
    "/feedback",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_json_from_allowed_origin)],
)
async def send_feedback(
    body: FeedbackIn,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    customer: OptionalCustomerSessionDep,
    limiter: FeedbackLimiterDep,
) -> FeedbackOut:
    message = normalize_message(body.message)
    contact = _normalize_contact(body.contact)
    page = _normalize_page(body.page)

    now = datetime.now(UTC)
    ip = client_ip(request) or "unknown"
    wait = limiter.retry_after(ip, settings.feedback_max_per_ip_per_hour, now)
    if wait is None:
        wait = await _site_wide_wait(session, settings.feedback_max_per_hour, now)
    if wait is not None:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            detail=TOO_MANY.format(wait=_wait_text(wait)),
            headers={"Retry-After": str(wait)},
        )

    sender = f"לקוח/ה רשום/ה #{customer.user.id}" if customer is not None else GUEST_SENDER
    await NotificationService(session, settings).notify_feedback(
        {"message": message, "contact": contact or NO_CONTACT, "page": page, "sender": sender}
    )
    await session.commit()
    limiter.record(ip, now)
    return FeedbackOut(message=THANK_YOU)


def normalize_message(raw: str) -> str:
    """Keep line breaks, turn other control characters (tabs too) into spaces, trim spaces and
    extra blank lines."""
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(
        char if char == "\n" or not unicodedata.category(char).startswith("C") else " "
        for char in text
    )
    lines = [" ".join(line.split()) for line in text.split("\n")]
    text = _EXTRA_BLANK_LINES.sub("\n\n", "\n".join(lines)).strip()
    if not MESSAGE_MIN_LENGTH <= len(text) <= MESSAGE_MAX_LENGTH:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=INVALID_MESSAGE)
    return text


def _normalize_contact(raw: str | None) -> str | None:
    if raw is None or not raw.strip():
        return None
    try:
        return parse_identifier(raw).value
    except InvalidIdentifierError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=INVALID_CONTACT) from exc


def _normalize_page(raw: str | None) -> str:
    """The site path the bubble was opened on; anything that is not a plain path becomes "/"."""
    if raw is None:
        return "/"
    page = raw.strip()
    if len(page) > PAGE_MAX_LENGTH or not _PAGE.fullmatch(page) or page.startswith("//"):
        return "/"
    return page


async def _site_wide_wait(session: SessionDep, limit: int, now: datetime) -> int | None:
    count, oldest = (
        await session.execute(
            select(func.count(), func.min(NotificationOutbox.created_at)).where(
                NotificationOutbox.template == NotificationType.FEEDBACK,
                NotificationOutbox.created_at > now - RATE_WINDOW,
            )
        )
    ).one()
    if count < limit or oldest is None:
        return None
    return max(1, math.ceil((oldest + RATE_WINDOW - now).total_seconds()))


def _wait_text(seconds: int) -> str:
    if seconds < 120:
        return "דקה" if seconds >= 60 else "פחות מדקה"
    return f"{math.ceil(seconds / 60)} דקות"

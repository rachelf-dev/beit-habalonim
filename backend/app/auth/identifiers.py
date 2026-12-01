"""Developer Header
HE: זיהוי ונרמול של מה שהלקוח הקליד בשדה "טלפון או מייל": מספר נייד ישראלי הופך לפורמט E.164
HE: (+9725XXXXXXXX), כתובת מייל עוברת בדיקת תקינות ואותיות קטנות, וכל דבר אחר נדחה.
HE: משמש את POST /api/auth/request-code ואת POST /api/auth/verify-code; אין לו נקודות קצה.
EN: Parses and normalizes the "phone or email" login field: an Israeli mobile number becomes E.164
EN: (+9725XXXXXXXX), an email address is validated and lowercased, anything else is rejected.
EN: Used by POST /api/auth/request-code and POST /api/auth/verify-code; no endpoints.
"""

import re
from dataclasses import dataclass

from email_validator import EmailNotValidError, validate_email

from app.domain.enums import IdentifierType

MAX_IDENTIFIER_LENGTH = 254

# Separators people type inside phone numbers.
_PHONE_SEPARATORS = re.compile(r"[\s\-().]")
# National significant number of an Israeli mobile line: 5X followed by 7 digits.
_ISRAELI_MOBILE = re.compile(r"^5[0-9]{8}$")


class InvalidIdentifierError(ValueError):
    """The input is neither an Israeli mobile number nor a valid email address."""


@dataclass(frozen=True)
class Identifier:
    value: str
    type: IdentifierType


def parse_identifier(raw: str) -> Identifier:
    text = raw.strip()
    if not text or len(text) > MAX_IDENTIFIER_LENGTH:
        raise InvalidIdentifierError(raw)
    if "@" in text:
        return Identifier(normalize_email(text), IdentifierType.EMAIL)
    return Identifier(normalize_israeli_mobile(text), IdentifierType.PHONE)


def normalize_email(text: str) -> str:
    try:
        result = validate_email(text, check_deliverability=False)
    except EmailNotValidError as exc:
        raise InvalidIdentifierError(text) from exc
    email = result.normalized.lower()
    if len(email) > MAX_IDENTIFIER_LENGTH:
        raise InvalidIdentifierError(text)
    return email


def normalize_israeli_mobile(text: str) -> str:
    """Accept 05X…, +9725X…, 009725X…, 9725X… and 5X…, with or without separators."""
    number = _PHONE_SEPARATORS.sub("", text)
    for prefix in ("+972", "00972", "972"):
        if number.startswith(prefix):
            number = number.removeprefix(prefix)
            break
    # "054…" locally, and "+972 054…" as some people write it.
    number = number.removeprefix("0")
    if not _ISRAELI_MOBILE.fullmatch(number):
        raise InvalidIdentifierError(text)
    return f"+972{number}"

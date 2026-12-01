"""Developer Header
HE: בדיקות יחידה לזיהוי ונרמול של שדה "טלפון או מייל": כל צורות הכתיבה של נייד ישראלי, מייל באותיות
HE: גדולות, ודחיית טלפון קווי, מספר זר וקלט לא תקין.
HE: בודקות את app/auth/identifiers.py; אין נקודות קצה.
EN: Unit tests for the "phone or email" field: every way to write an Israeli mobile number, email
EN: case, and rejection of landlines, foreign numbers and junk input.
EN: Tests app/auth/identifiers.py; no endpoints.
"""

import pytest

from app.auth.identifiers import InvalidIdentifierError, parse_identifier
from app.domain.enums import IdentifierType


@pytest.mark.parametrize(
    "raw",
    [
        "0541234567",
        "054-123-4567",
        "054 123 4567",
        "(054) 123-4567",
        "+972541234567",
        "+972-54-123-4567",
        "+972 054 123 4567",
        "00972541234567",
        "972541234567",
        "541234567",
        "  0541234567  ",
    ],
)
def test_israeli_mobile_is_normalized_to_e164(raw: str) -> None:
    identifier = parse_identifier(raw)
    assert identifier.type is IdentifierType.PHONE
    assert identifier.value == "+972541234567"


@pytest.mark.parametrize(
    "raw",
    [
        "031234567",  # landline
        "+97231234567",  # landline with country code
        "05412345",  # too short
        "05412345678",  # too long
        "+14155552671",  # foreign number
        "054123456a",
        "hello",
        "",
        "   ",
        "+",
    ],
)
def test_invalid_phone_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidIdentifierError):
        parse_identifier(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("dana@example.com", "dana@example.com"),
        ("Dana.Levi@Example.COM", "dana.levi@example.com"),
        ("  dana@example.co.il ", "dana@example.co.il"),
    ],
)
def test_email_is_lowercased(raw: str, expected: str) -> None:
    identifier = parse_identifier(raw)
    assert identifier.type is IdentifierType.EMAIL
    assert identifier.value == expected


@pytest.mark.parametrize(
    "raw", ["dana@", "@example.com", "dana@@example.com", "dana@example", "da na@example.com"]
)
def test_invalid_email_is_rejected(raw: str) -> None:
    with pytest.raises(InvalidIdentifierError):
        parse_identifier(raw)


def test_overlong_input_is_rejected() -> None:
    with pytest.raises(InvalidIdentifierError):
        parse_identifier("a" * 250 + "@example.com")

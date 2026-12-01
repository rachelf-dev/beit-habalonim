"""Developer Header
HE: בדיקות יחידה לסיסמת המנהלת: הצפנה ואימות ב-Argon2id, אימות מדומה לכתובת לא קיימת, זיהוי צורך
HE: בהצפנה מחדש ומדיניות החוזק (אורך מינימלי, תווים שונים, חלק מהמייל ורצפים נפוצים).
HE: בודקות את app/auth/passwords.py; אין נקודות קצה.
EN: Unit tests for the admin password: Argon2id hashing and verification, the dummy check for an
EN: unknown email, rehash detection and the strength policy (minimum length, distinct characters,
EN: part of the email, common sequences). Tests app/auth/passwords.py; no endpoints.
"""

import pytest
from argon2 import PasswordHasher

from app.auth.passwords import (
    WeakPasswordError,
    check_password_strength,
    hash_password,
    needs_rehash,
    verify_password,
)
from tests.conftest import make_settings

STRONG = "Purple-Ribbon-Sky-42!"
EMAIL = "shop.owner@example.com"


def test_hash_is_argon2id_and_verifies() -> None:
    password_hash = hash_password(STRONG)
    assert password_hash.startswith("$argon2id$")
    assert STRONG not in password_hash
    assert verify_password(password_hash, STRONG)
    assert not verify_password(password_hash, STRONG + "x")


def test_missing_hash_never_verifies() -> None:
    assert not verify_password(None, STRONG)
    assert not verify_password(None, "dummy-password-for-timing-only")


def test_broken_hash_does_not_raise() -> None:
    assert not verify_password("not-a-hash", STRONG)


def test_weaker_parameters_need_rehash() -> None:
    old_hash = PasswordHasher(time_cost=1, memory_cost=8 * 1024).hash(STRONG)
    assert needs_rehash(old_hash)
    assert not needs_rehash(hash_password(STRONG))


def test_strong_password_passes() -> None:
    check_password_strength(STRONG, EMAIL, make_settings())


@pytest.mark.parametrize(
    "password",
    [
        "Short-Pass-1!",  # under 16 characters
        "abababababababababab",  # too few different characters
        "Shop.Owner-Strong-Pass",  # contains the email's local part
        "My-Password-Is-Long-1",  # common word
        "Xy-123456-Long-Phrase",  # common sequence
        " Purple-Ribbon-Sky-42",  # leading whitespace
        "a" * 300,  # too long
    ],
)
def test_weak_passwords_are_rejected(password: str) -> None:
    with pytest.raises(WeakPasswordError):
        check_password_strength(password, EMAIL, make_settings())


def test_minimum_length_comes_from_settings() -> None:
    password = "Purple-Ribbon-Sky-42!"  # 21 characters
    check_password_strength(password, EMAIL, make_settings(admin_password_min_length=21))
    with pytest.raises(WeakPasswordError, match="22"):
        check_password_strength(password, EMAIL, make_settings(admin_password_min_length=22))

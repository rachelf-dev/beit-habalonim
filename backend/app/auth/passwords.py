"""Developer Header
HE: סיסמת המנהלת: הצפנה ב-Argon2id, אימות (כולל הצפנה מדומה לכתובת לא קיימת כדי שזמן התגובה לא יחשוף
HE: אותה), זיהוי צורך בהצפנה מחדש, ובדיקת חוזק (אורך מינימלי מההגדרות, בלי חלק מהמייל ובלי
HE: רצפים נפוצים).
HE: משמש את POST /api/admin/auth/login ואת סקריפט create_admin; אין לו נקודות קצה.
EN: Admin password handling: Argon2id hashing, verification (with a dummy hash for an unknown email
EN: so timing does not reveal it), rehash detection, and the strength policy (minimum length from
EN: settings, no part of the email, no common sequences). Used by POST /api/admin/auth/login and
EN: the create_admin script; no endpoints.
"""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import Settings

# Longer input only costs hashing time; no real passphrase needs more.
PASSWORD_MAX_LENGTH = 256
MIN_DISTINCT_CHARACTERS = 6
# Lowercase substrings that make a long password easy to guess.
COMMON_SEQUENCES = (
    "password",
    "qwerty",
    "asdfgh",
    "123456",
    "654321",
    "abcdef",
    "111111",
    "000000",
    "balonim",
    "balloon",
)

_hasher = PasswordHasher()
# Verified against when the email is unknown, so both paths take the same time.
_DUMMY_HASH = _hasher.hash("dummy-password-for-timing-only")


class WeakPasswordError(ValueError):
    """The message is shown to the operator of the create_admin script."""


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    """True when the password matches. With no hash, runs a dummy check and returns False."""
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


def check_password_strength(password: str, email: str, settings: Settings) -> None:
    """Raise WeakPasswordError when the password does not meet the admin policy."""
    min_length = settings.admin_password_min_length
    if len(password) < min_length:
        raise WeakPasswordError(f"The password must be at least {min_length} characters long.")
    if len(password) > PASSWORD_MAX_LENGTH:
        raise WeakPasswordError(f"The password must be at most {PASSWORD_MAX_LENGTH} characters.")
    if password != password.strip():
        raise WeakPasswordError("The password must not start or end with whitespace.")
    if len(set(password)) < MIN_DISTINCT_CHARACTERS:
        raise WeakPasswordError(
            f"The password must contain at least {MIN_DISTINCT_CHARACTERS} different characters."
        )
    lowered = password.lower()
    local_part = email.split("@", 1)[0].lower()
    if len(local_part) >= 3 and local_part in lowered:
        raise WeakPasswordError("The password must not contain the email address.")
    for sequence in COMMON_SEQUENCES:
        if sequence in lowered:
            raise WeakPasswordError(f'The password must not contain "{sequence}".')

"""Developer Header
HE: בדיקות למגביל הקצב שבזיכרון: חלון נע של שעה, זמן המתנה נכון וזיכרון חסום במספר המפתחות.
HE: בודקות את app/core/rate_limit.py; אין נקודות קצה.
EN: Tests for the in-memory rate limiter: the sliding one-hour window, the correct wait time and
EN: bounded memory by number of keys. Tests app/core/rate_limit.py; no endpoints.
"""

from datetime import UTC, datetime, timedelta

from app.core.rate_limit import SlidingWindowLimiter

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def test_limit_and_sliding_window() -> None:
    limiter = SlidingWindowLimiter()
    assert limiter.retry_after("ip", 2, T0) is None
    limiter.record("ip", T0)
    limiter.record("ip", T0 + timedelta(minutes=10))

    assert limiter.retry_after("ip", 2, T0 + timedelta(minutes=20)) == 40 * 60
    assert limiter.retry_after("other", 2, T0 + timedelta(minutes=20)) is None
    # The first hit leaves the window after an hour.
    assert limiter.retry_after("ip", 2, T0 + timedelta(hours=1)) is None


def test_memory_is_bounded() -> None:
    limiter = SlidingWindowLimiter(max_keys=3)
    for i in range(3):
        limiter.record(f"ip{i}", T0 + timedelta(seconds=i))
    limiter.record("new", T0 + timedelta(seconds=10))

    # The oldest key was dropped to make room.
    assert limiter.retry_after("ip0", 1, T0 + timedelta(seconds=11)) is None
    assert limiter.retry_after("ip2", 1, T0 + timedelta(seconds=11)) is not None
    assert limiter.retry_after("new", 1, T0 + timedelta(seconds=11)) is not None

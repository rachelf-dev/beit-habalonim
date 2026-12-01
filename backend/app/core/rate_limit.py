"""Developer Header
HE: מגביל קצב בזיכרון התהליך: חלון נע של שעה לכל מפתח (למשל כתובת IP), למקרים שאין להם טבלה במסד.
HE: משמש את POST /api/feedback; אין לו נקודות קצה. המונים מתאפסים בהפעלה מחדש של השרת.
EN: In-process rate limiter: a sliding one-hour window per key (such as an IP address), for actions
EN: that have no table of their own. Used by POST /api/feedback; no endpoints. Counts reset when the
EN: server restarts, which is fine for a single-process deployment (SPEC 4).
"""

import math
from collections import deque
from datetime import datetime, timedelta


class SlidingWindowLimiter:
    def __init__(self, window: timedelta = timedelta(hours=1), max_keys: int = 10_000) -> None:
        self._window = window
        self._max_keys = max_keys
        self._hits: dict[str, deque[datetime]] = {}

    def retry_after(self, key: str, limit: int, now: datetime) -> int | None:
        """Seconds until the key may act again, or None when it is under the limit."""
        hits = self._prune(key, now)
        if len(hits) < limit:
            return None
        return max(1, math.ceil((hits[0] + self._window - now).total_seconds()))

    def record(self, key: str, now: datetime) -> None:
        if key not in self._hits and len(self._hits) >= self._max_keys:
            self._drop_stale(now)
        self._hits.setdefault(key, deque()).append(now)

    def _prune(self, key: str, now: datetime) -> deque[datetime]:
        hits = self._hits.get(key, deque())
        while hits and hits[0] <= now - self._window:
            hits.popleft()
        if not hits:
            self._hits.pop(key, None)
        return hits

    def _drop_stale(self, now: datetime) -> None:
        """Keep memory bounded: forget keys with no hits in the window, then the oldest keys."""
        for key in list(self._hits):
            self._prune(key, now)
        while len(self._hits) >= self._max_keys:
            oldest = min(self._hits, key=lambda k: self._hits[k][-1])
            del self._hits[oldest]

from __future__ import annotations

from collections import deque
from threading import Lock
from time import monotonic

MAX_BUCKETS = 20_000
STALE_AFTER_SECONDS = 3600


class MemoryRateLimiter:
    """Small in-process limiter. Replace with Redis before horizontal scaling."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._hits: dict[str, deque[float]] = {}

    def hit(self, key: str, *, limit: int, window_seconds: int) -> int | None:
        now = monotonic()
        with self._lock:
            if len(self._hits) >= MAX_BUCKETS:
                self._prune(now)
            bucket = self._hits.setdefault(key, deque())
            cutoff = now - window_seconds
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= limit:
                retry_after = max(1, int(window_seconds - (now - bucket[0])))
                return retry_after

            bucket.append(now)
            return None

    def _prune(self, now: float) -> None:
        stale = [
            key
            for key, bucket in self._hits.items()
            if not bucket or bucket[-1] <= now - STALE_AFTER_SECONDS
        ]
        for key in stale:
            self._hits.pop(key, None)

        if len(self._hits) < MAX_BUCKETS:
            return
        # Still full: evict the oldest quarter. This bounds memory during a
        # flood of unique keys; use a shared limiter in production.
        oldest = sorted(self._hits, key=lambda key: self._hits[key][0] if self._hits[key] else 0)
        for key in oldest[: max(1, MAX_BUCKETS // 4)]:
            self._hits.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = MemoryRateLimiter()

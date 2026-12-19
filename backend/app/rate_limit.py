"""In-memory per-process rate limiting.

This mirrors the legacy Django LocMemCache throttles: state is local to one
Python process. With several API workers the effective limit is
``workers * limit``; see README ("Rate limiting"). Tests only need this module,
not Redis.
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    retry_after_seconds: int = 0


class RateLimiter:
    """Sliding-window limiter keyed by an arbitrary string (the client IP)."""

    def __init__(
        self,
        limit: int,
        window_seconds: float,
        *,
        clock: Callable[[], float] | None = None,
        cleanup_threshold: int = 1024,
    ) -> None:
        if limit < 1:
            raise ValueError("limit must be >= 1")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be > 0")
        self.limit = limit
        self.window_seconds = float(window_seconds)
        self._clock = clock or time.monotonic
        self._cleanup_threshold = cleanup_threshold
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> RateLimitDecision:
        """Record a hit for ``key`` if allowed, otherwise return a denial."""
        now = self._clock()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._hits.get(key)
            if bucket is None:
                bucket = deque()
                self._hits[key] = bucket
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.limit:
                retry_after = max(1, math.ceil(self.window_seconds - (now - bucket[0])))
                return RateLimitDecision(False, retry_after)
            bucket.append(now)
            if len(self._hits) > self._cleanup_threshold:
                self._cleanup(cutoff)
            return RateLimitDecision(True)

    def _cleanup(self, cutoff: float) -> None:
        stale = [key for key, bucket in self._hits.items() if not bucket or bucket[-1] <= cutoff]
        for key in stale:
            del self._hits[key]

    def reset(self) -> None:
        """Drop all state (used by tests; not needed in normal operation)."""
        with self._lock:
            self._hits.clear()

from __future__ import annotations

import pytest

from app.rate_limit import RateLimiter


class FakeClock:
    def __init__(self, now: float) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def test_tracker_limit_120_per_minute() -> None:
    clock = FakeClock(1000.0)
    limiter = RateLimiter(limit=120, window_seconds=60, clock=clock)
    for _ in range(120):
        assert limiter.check("203.0.113.1").allowed
    denied = limiter.check("203.0.113.1")
    assert denied.allowed is False
    assert denied.retry_after_seconds == 60
    # Every IP has its own bucket.
    assert limiter.check("203.0.113.2").allowed
    # The window is sliding: after 60 seconds the IP is allowed again.
    clock.now += 60.0
    assert limiter.check("203.0.113.1").allowed


def test_contact_limit_5_per_hour() -> None:
    clock = FakeClock(0.0)
    limiter = RateLimiter(limit=5, window_seconds=3600, clock=clock)
    for _ in range(5):
        assert limiter.check("198.51.100.7").allowed
    denied = limiter.check("198.51.100.7")
    assert denied.allowed is False
    assert denied.retry_after_seconds == 3600
    clock.now += 3600.0
    assert limiter.check("198.51.100.7").allowed


def test_invalid_constructor_arguments() -> None:
    with pytest.raises(ValueError):
        RateLimiter(limit=0, window_seconds=60)
    with pytest.raises(ValueError):
        RateLimiter(limit=1, window_seconds=0)


def test_reset_clears_state() -> None:
    limiter = RateLimiter(limit=1, window_seconds=60, clock=lambda: 0.0)
    assert limiter.check("x").allowed
    assert not limiter.check("x").allowed
    limiter.reset()
    assert limiter.check("x").allowed

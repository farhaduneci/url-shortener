import pytest

from app.middleware.rate_limit import InMemoryRateLimit


def test_rate_limiter_exceeds_after_limit():
    limiter = InMemoryRateLimit(requests_per_minute=2)
    key = "1.2.3.4"
    assert limiter.is_exceeded(key) is False
    assert limiter.is_exceeded(key) is False
    assert limiter.is_exceeded(key) is True

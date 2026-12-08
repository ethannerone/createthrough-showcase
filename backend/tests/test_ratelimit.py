"""Unit tests for services.ratelimit — exercises the Redis path with a fake
client and the in-memory fallback. The FastAPI dependencies themselves are
no-ops under TESTING, so we test the `_record` core directly."""
import time

from services import ratelimit


class FakeRedis:
    """Minimal stand-in implementing the one call the limiter makes."""

    def __init__(self):
        self.counts: dict[str, int] = {}
        self.ttls: dict[str, int] = {}
        self.fail = False

    def eval(self, script, numkeys, key, ttl):
        if self.fail:
            raise ConnectionError("redis down")
        self.counts[key] = self.counts.get(key, 0) + 1
        if self.counts[key] == 1:
            self.ttls[key] = int(ttl)
        return self.counts[key]


def _reset(monkeypatch, client):
    monkeypatch.setattr(ratelimit, "_get_redis", lambda: client)
    ratelimit._hits.clear()


def test_redis_path_allows_up_to_limit_then_blocks(monkeypatch):
    fake = FakeRedis()
    _reset(monkeypatch, fake)
    key = "t:1.2.3.4"
    assert all(ratelimit._record(key, 3, 60) for _ in range(3))
    assert ratelimit._record(key, 3, 60) is False
    assert fake.ttls[ratelimit.KEY_PREFIX + key] == 60


def test_redis_keys_are_isolated_per_identity(monkeypatch):
    fake = FakeRedis()
    _reset(monkeypatch, fake)
    assert ratelimit._record("s:a", 1, 60)
    assert ratelimit._record("s:b", 1, 60)
    assert ratelimit._record("s:a", 1, 60) is False


def test_falls_back_to_memory_when_redis_errors(monkeypatch):
    fake = FakeRedis()
    fake.fail = True
    _reset(monkeypatch, fake)
    key = "t:fallback"
    assert ratelimit._record(key, 2, 60)
    assert ratelimit._record(key, 2, 60)
    assert ratelimit._record(key, 2, 60) is False
    assert key in ratelimit._hits  # served by the in-process window


def test_memory_window_expires(monkeypatch):
    _reset(monkeypatch, None)
    key = "t:expire"
    assert ratelimit._record(key, 1, 60)
    assert ratelimit._record(key, 1, 60) is False
    # Age the recorded hit past the window.
    ratelimit._hits[key][0] = time.time() - 61
    assert ratelimit._record(key, 1, 60)


def test_client_ip_prefers_forwarded_for():
    class Req:
        headers = {"x-forwarded-for": "203.0.113.9, 10.0.0.1"}
        client = type("C", (), {"host": "10.0.0.1"})()

    assert ratelimit._client_ip(Req()) == "203.0.113.9"

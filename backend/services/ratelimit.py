"""Rate limiting backed by Redis, with an in-process fallback.

Two primitives, both keyed by an arbitrary identity (client IP for endpoint
throttles, user id for quotas):

* ``rate_limit(times, seconds, scope)`` — FastAPI dependency factory.
* ``enforce_daily_quota(identity, limit, scope)`` — call inside a handler.

Backend selection: Redis at ``settings.redis_url`` when reachable, so limits are
shared across every API task behind the load balancer. If Redis is unavailable
we degrade to a per-process sliding window rather than failing open. Disabled
entirely under tests (``TESTING`` env var).
"""
import os
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

from config import settings

_TESTING = bool(os.getenv("TESTING"))
KEY_PREFIX = "rl:"

# ── Redis backend ────────────────────────────────────────────────────────────

_redis_client = None
_redis_checked_at = 0.0
_REDIS_RETRY_SECONDS = 30.0


def _get_redis():
    """Cached Redis client; re-probes every 30s after a failure so an outage
    doesn't pin us to the in-memory fallback forever."""
    global _redis_client, _redis_checked_at
    now = time.time()
    if _redis_client is not None:
        return _redis_client
    if now - _redis_checked_at < _REDIS_RETRY_SECONDS:
        return None
    _redis_checked_at = now
    try:
        import redis as redis_lib
        client = redis_lib.from_url(
            settings.redis_url, socket_connect_timeout=0.5, socket_timeout=0.5
        )
        client.ping()
        _redis_client = client
        return client
    except Exception:
        return None


# Fixed-window counter: INCR + EXPIRE on first hit. Atomic, one round trip,
# and the window granularity is fine for abuse throttles and daily quotas.
_INCR_SCRIPT = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return current
"""


def _record_redis(client, key: str, times: int, seconds: int) -> bool | None:
    """True/False if Redis answered; None if it errored (caller falls back)."""
    global _redis_client
    try:
        count = client.eval(_INCR_SCRIPT, 1, KEY_PREFIX + key, seconds)
        return int(count) <= times
    except Exception:
        _redis_client = None  # force a re-probe next time
        return None


# ── In-process fallback ──────────────────────────────────────────────────────

_lock = threading.Lock()
_hits: dict[str, deque] = defaultdict(deque)


def _record_memory(key: str, times: int, seconds: int) -> bool:
    now = time.time()
    with _lock:
        dq = _hits[key]
        cutoff = now - seconds
        while dq and dq[0] <= cutoff:
            dq.popleft()
        if len(dq) >= times:
            return False
        dq.append(now)
        return True


def _record(key: str, times: int, seconds: int) -> bool:
    """Return True if the call is allowed, False if the limit is exceeded."""
    client = _get_redis()
    if client is not None:
        result = _record_redis(client, key, times, seconds)
        if result is not None:
            return result
    return _record_memory(key, times, seconds)


# ── Public API ───────────────────────────────────────────────────────────────

def _client_ip(request: Request) -> str:
    # Behind an ALB the peer address is the load balancer; trust the first hop
    # in X-Forwarded-For. Only the ALB can reach the tasks (security group), so
    # the header can't be spoofed from outside.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(times: int, seconds: int, scope: str):
    """FastAPI dependency factory. Limits to `times` requests per `seconds` per client IP."""

    def dependency(request: Request) -> None:
        if _TESTING:
            return
        if not _record(f"{scope}:{_client_ip(request)}", times, seconds):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please slow down and try again shortly.",
            )

    return dependency


def enforce_daily_quota(identity: str, limit: int, scope: str) -> None:
    """Per-identity daily quota (e.g. cost-bearing AI calls). No-op under tests."""
    if _TESTING:
        return
    if not _record(f"{scope}:{identity}", limit, 60 * 60 * 24):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Daily limit reached for this action. Try again tomorrow.",
        )

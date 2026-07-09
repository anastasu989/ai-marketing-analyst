"""Redis client factory, health ping, and a distributed lock helper.

The client is created from ``settings.redis_url``. Functions accept an optional
``client`` argument so tests can inject an in-memory ``fakeredis`` instance
without a running server.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager, suppress
from functools import lru_cache
from typing import TYPE_CHECKING

import redis

from app.core.config import get_settings

if TYPE_CHECKING:
    from redis import Redis


@lru_cache(maxsize=1)
def get_redis() -> Redis:
    """Return the process-wide Redis client (decoded responses)."""
    settings = get_settings()
    return redis.Redis.from_url(settings.redis_url, decode_responses=True)


def ping(client: Redis | None = None) -> bool:
    """Return True if Redis responds to PING, False otherwise (never raises)."""
    try:
        return bool((client or get_redis()).ping())
    except Exception:
        return False


@contextmanager
def lock(
    name: str,
    *,
    timeout: float = 30.0,
    blocking_timeout: float = 5.0,
    client: Redis | None = None,
) -> Iterator[bool]:
    """Acquire a distributed lock, yielding whether it was acquired.

    Used later (e.g. scheduler leader election, S17). ``timeout`` bounds how long
    the lock is held; ``blocking_timeout`` how long we wait to acquire it.
    """
    redis_lock = (client or get_redis()).lock(
        name, timeout=timeout, blocking_timeout=blocking_timeout
    )
    acquired = redis_lock.acquire(blocking=True)
    try:
        yield bool(acquired)
    finally:
        if acquired:
            # Lock may have expired; safe to ignore on release.
            with suppress(Exception):
                redis_lock.release()

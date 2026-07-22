"""Retry with exponential backoff (used by connectors around fetch calls)."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

from app.core.observability import get_logger

T = TypeVar("T")

logger = get_logger("app.connectors.retry")


def retry_call(
    fn: Callable[[], T],
    *,
    attempts: int = 3,
    base_delay: float = 0.2,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Call ``fn`` up to ``attempts`` times with exponential backoff.

    Re-raises the last exception if all attempts fail. ``sleep`` is injectable
    so tests run without real delays.
    """
    if attempts < 1:
        raise ValueError("attempts must be >= 1")
    last: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except Exception as exc:
            last = exc
            if attempt >= attempts:
                break
            delay = base_delay * (2 ** (attempt - 1))
            logger.warning("connector.retry", extra={"attempt": attempt, "delay": delay})
            sleep(delay)
    assert last is not None
    raise last

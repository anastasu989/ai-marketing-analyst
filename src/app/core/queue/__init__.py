"""Background task queue: registry, broker abstraction, idempotency.

Note: the Redis-backed broker and worker loop are imported lazily (inside
``get_broker`` / where needed) so importing this package does not require the
``redis`` dependency — the in-memory broker and registry stay dependency-free
for tests.
"""

from __future__ import annotations

from app.core.queue.broker import Broker, Message
from app.core.queue.idempotency import make_idempotency_key
from app.core.queue.memory import InMemoryBroker
from app.core.queue.names import (
    DEFAULT_MAX_ATTEMPTS,
    IDEMPOTENCY_TTL_SECONDS,
    WORKER_QUEUES,
    Queue,
)
from app.core.queue.registry import TaskDef, TaskRegistry, registry, task

__all__ = [
    "DEFAULT_MAX_ATTEMPTS",
    "IDEMPOTENCY_TTL_SECONDS",
    "WORKER_QUEUES",
    "Broker",
    "InMemoryBroker",
    "Message",
    "Queue",
    "TaskDef",
    "TaskRegistry",
    "get_broker",
    "make_idempotency_key",
    "registry",
    "task",
]


def get_broker() -> Broker:
    """Return the process-wide broker (Redis-backed)."""
    from app.core.queue.redis_broker import RedisBroker

    return RedisBroker()

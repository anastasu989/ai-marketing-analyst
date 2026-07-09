"""Broker abstraction: message model and the ``Broker`` interface.

Two implementations exist: :class:`~app.core.queue.memory.InMemoryBroker`
(deterministic, dependency-free — used for tests and local logic) and
:class:`~app.core.queue.redis_broker.RedisBroker` (real async execution).
Keeping this interface thin lets us swap the execution engine later (e.g. a
managed orchestrator) without touching business code.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.core.queue.names import Queue


@dataclass
class Message:
    """A unit of work on a queue."""

    task: str
    payload: dict[str, Any]
    queue: Queue
    idempotency_key: str | None = None
    attempts: int = 0
    id: str = field(default_factory=lambda: uuid.uuid4().hex)


class Broker(ABC):
    """Enqueue/consume interface for background work."""

    @abstractmethod
    def enqueue(
        self,
        task_name: str,
        payload: dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
        queue: Queue | None = None,
    ) -> bool:
        """Enqueue a task.

        Returns ``True`` if enqueued, ``False`` if skipped as a duplicate
        (an ``idempotency_key`` that was already seen).
        """

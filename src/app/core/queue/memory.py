"""In-memory broker.

Deterministic and dependency-free. Used by tests and to satisfy the S2 DoD
("a demo task passes through the queue idempotently") without any external
service. Mirrors the semantics of the Redis broker: idempotent enqueue, bounded
retries, and a dead-letter list.
"""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Any

from app.core.observability import get_logger
from app.core.queue.broker import Broker, Message
from app.core.queue.names import Queue
from app.core.queue.registry import TaskRegistry, registry

logger = get_logger("app.core.queue.memory")


class InMemoryBroker(Broker):
    def __init__(self, registry_: TaskRegistry | None = None) -> None:
        self._registry = registry_ or registry
        self._queues: dict[Queue, deque[Message]] = defaultdict(deque)
        self._seen: set[str] = set()
        self.dead_letter: list[Message] = []

    def enqueue(
        self,
        task_name: str,
        payload: dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
        queue: Queue | None = None,
    ) -> bool:
        if idempotency_key is not None:
            if idempotency_key in self._seen:
                logger.info("queue.dedup", extra={"task": task_name, "key": idempotency_key})
                return False
            self._seen.add(idempotency_key)
        task_def = self._registry.get(task_name)
        target_queue = queue or task_def.queue
        self._queues[target_queue].append(
            Message(
                task=task_name,
                payload=payload or {},
                queue=target_queue,
                idempotency_key=idempotency_key,
            )
        )
        return True

    def pending(self) -> int:
        return sum(len(q) for q in self._queues.values())

    def process_all(self, max_cycles: int = 10_000) -> int:
        """Run all queued messages (including retries) to completion.

        Returns the number of message executions attempted.
        """
        processed = 0
        cycles = 0
        while any(self._queues.values()) and cycles < max_cycles:
            for queue in list(self._queues.keys()):
                dq = self._queues[queue]
                if dq:
                    self._run(dq.popleft())
                    processed += 1
            cycles += 1
        return processed

    def _run(self, message: Message) -> None:
        task_def = self._registry.get(message.task)
        try:
            task_def.func(**message.payload)
        except Exception:
            message.attempts += 1
            if message.attempts >= task_def.max_attempts:
                logger.warning(
                    "queue.dead_letter",
                    extra={"task": message.task, "attempts": message.attempts},
                )
                self.dead_letter.append(message)
            else:
                self._queues[message.queue].append(message)

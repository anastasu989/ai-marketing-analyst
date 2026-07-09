"""Redis broker (reliable-list pattern).

Enqueue with ``LPUSH`` to ``queue:{name}``; a consumer reserves the oldest item
by moving it to ``queue:{name}:processing`` (``RPOPLPUSH``), runs the handler,
then acknowledges by removing it (``LREM``). On failure the attempt counter is
incremented and the message is re-queued, or moved to the ``dead_letter`` queue
after ``max_attempts``. Idempotency uses ``SET NX`` with a TTL; the durable
guarantee remains DB unique keys (Architecture v1.0 D13).

Dependency-light (redis-py only), no process forking — so it runs the same on
Windows and Linux (workers run in Linux containers anyway). Blocking-consume and
visibility-timeout hardening are added when real ingestion tasks land (S4).
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from app.core.observability import get_logger
from app.core.queue.broker import Broker, Message
from app.core.queue.names import IDEMPOTENCY_TTL_SECONDS, Queue
from app.core.queue.registry import TaskRegistry, registry

if TYPE_CHECKING:
    from redis import Redis

logger = get_logger("app.core.queue.redis")


class RedisBroker(Broker):
    def __init__(
        self,
        client: Redis | None = None,
        registry_: TaskRegistry | None = None,
        idempotency_ttl: int = IDEMPOTENCY_TTL_SECONDS,
    ) -> None:
        if client is None:
            from app.core.cache import get_redis

            client = get_redis()
        self._client = client
        self._registry = registry_ or registry
        self._ttl = idempotency_ttl

    # --- key helpers -------------------------------------------------------
    @staticmethod
    def _key(queue: Queue) -> str:
        return f"queue:{queue.value}"

    @staticmethod
    def _processing_key(queue: Queue) -> str:
        return f"queue:{queue.value}:processing"

    @staticmethod
    def _idem_key(key: str) -> str:
        return f"idemp:{key}"

    # --- (de)serialization -------------------------------------------------
    @staticmethod
    def _dumps(message: Message) -> str:
        return json.dumps(
            {
                "id": message.id,
                "task": message.task,
                "payload": message.payload,
                "queue": message.queue.value,
                "idempotency_key": message.idempotency_key,
                "attempts": message.attempts,
            },
            separators=(",", ":"),
        )

    @staticmethod
    def _loads(raw: str) -> Message:
        data: dict[str, Any] = json.loads(raw)
        return Message(
            task=data["task"],
            payload=data["payload"],
            queue=Queue(data["queue"]),
            idempotency_key=data.get("idempotency_key"),
            attempts=data.get("attempts", 0),
            id=data["id"],
        )

    @staticmethod
    def _as_str(value: str | bytes) -> str:
        """Normalize a redis reply to ``str``.

        redis-py's type stubs return ``str | bytes`` because they cannot know the
        client was created with ``decode_responses=True``. At runtime our client
        decodes to ``str``; this keeps types honest for clients that do not.
        """
        return value.decode() if isinstance(value, bytes) else value

    # --- API ---------------------------------------------------------------
    def enqueue(
        self,
        task_name: str,
        payload: dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
        queue: Queue | None = None,
    ) -> bool:
        task_def = self._registry.get(task_name)
        target = queue or task_def.queue
        if idempotency_key is not None:
            reserved = self._client.set(
                self._idem_key(idempotency_key), "1", nx=True, ex=self._ttl
            )
            if not reserved:
                logger.info("queue.dedup", extra={"task": task_name, "key": idempotency_key})
                return False
        message = Message(
            task=task_name,
            payload=payload or {},
            queue=target,
            idempotency_key=idempotency_key,
        )
        self._client.lpush(self._key(target), self._dumps(message))
        return True

    def process_one(self, queues: Iterable[Queue]) -> bool:
        """Reserve and handle one message from the first non-empty queue.

        Returns True if a message was handled, False if all queues were empty.
        """
        for queue in queues:
            raw = self._client.rpoplpush(self._key(queue), self._processing_key(queue))
            if raw is not None:
                self._handle(queue, self._as_str(raw))
                return True
        return False

    def recover(self, queues: Iterable[Queue]) -> int:
        """Re-queue messages orphaned in processing lists (crash recovery)."""
        recovered = 0
        for queue in queues:
            while True:
                raw = self._client.rpoplpush(self._processing_key(queue), self._key(queue))
                if raw is None:
                    break
                recovered += 1
        if recovered:
            logger.info("queue.recovered", extra={"count": recovered})
        return recovered

    # --- internals ---------------------------------------------------------
    def _handle(self, queue: Queue, raw: str) -> None:
        message = self._loads(raw)
        task_def = self._registry.get(message.task)
        try:
            task_def.func(**message.payload)
            self._client.lrem(self._processing_key(queue), 1, raw)
        except Exception:
            self._client.lrem(self._processing_key(queue), 1, raw)
            message.attempts += 1
            if message.attempts >= task_def.max_attempts:
                logger.warning(
                    "queue.dead_letter",
                    extra={"task": message.task, "attempts": message.attempts},
                )
                self._client.lpush(self._key(Queue.DEAD_LETTER), self._dumps(message))
            else:
                self._client.lpush(self._key(queue), self._dumps(message))

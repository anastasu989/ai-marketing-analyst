"""Worker consume loop.

Polls the given queues in priority order, sleeping briefly when idle. Recovers
orphaned in-flight messages on start. Stops gracefully when ``stop`` is set.
Real ingestion/AI/report tasks (S4+) register handlers that this loop executes.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterable

from app.core.observability import get_logger
from app.core.queue.names import WORKER_QUEUES, Queue
from app.core.queue.redis_broker import RedisBroker

logger = get_logger("app.core.queue.worker")


def run_worker(
    broker: RedisBroker,
    queues: Iterable[Queue] = WORKER_QUEUES,
    *,
    stop: threading.Event | None = None,
    idle_sleep: float = 1.0,
) -> None:
    """Consume ``queues`` until ``stop`` is set."""
    queues = tuple(queues)
    stop = stop or threading.Event()
    broker.recover(queues)
    logger.info("worker.consume.start", extra={"queues": [q.value for q in queues]})
    while not stop.is_set():
        try:
            handled = broker.process_one(queues)
        except Exception:
            logger.exception("worker.process.error")
            handled = False
        if not handled:
            time.sleep(idle_sleep)
    logger.info("worker.consume.stop")

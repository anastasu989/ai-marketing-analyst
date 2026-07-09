"""Queue names and shared queue constants (Architecture v1.0 D12)."""

from __future__ import annotations

from enum import StrEnum


class Queue(StrEnum):
    """The MVP queue topology (TD-03 §3.4)."""

    INGESTION = "ingestion"
    ANALYTICS = "analytics"
    REPORTS = "reports"
    AI = "ai"
    ALERTS = "alerts"
    MAINTENANCE = "maintenance"
    DEAD_LETTER = "dead_letter"


# Queues a worker consumes by default (dead_letter is drained manually).
WORKER_QUEUES: tuple[Queue, ...] = (
    Queue.AI,
    Queue.ALERTS,
    Queue.REPORTS,
    Queue.INGESTION,
    Queue.ANALYTICS,
    Queue.MAINTENANCE,
)

DEFAULT_MAX_ATTEMPTS = 5

# TTL (seconds) for idempotency markers. Long enough to dedup retried deliveries,
# short enough not to grow unbounded. Downstream DB unique keys are the durable
# guarantee (Architecture v1.0 D13); this is an optimization.
IDEMPOTENCY_TTL_SECONDS = 24 * 60 * 60

"""Task registry.

Tasks are plain functions registered by name with a target queue and a retry
budget. The broker looks tasks up by name when processing messages.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.core.queue.names import DEFAULT_MAX_ATTEMPTS, Queue

TaskFunc = Callable[..., Any]


@dataclass(frozen=True)
class TaskDef:
    name: str
    func: TaskFunc
    queue: Queue
    max_attempts: int


class TaskRegistry:
    """Name -> :class:`TaskDef` mapping."""

    def __init__(self) -> None:
        self._tasks: dict[str, TaskDef] = {}

    def register(
        self, name: str, func: TaskFunc, queue: Queue, max_attempts: int
    ) -> None:
        if name in self._tasks:
            raise ValueError(f"Task '{name}' is already registered.")
        self._tasks[name] = TaskDef(name=name, func=func, queue=queue, max_attempts=max_attempts)

    def get(self, name: str) -> TaskDef:
        try:
            return self._tasks[name]
        except KeyError as exc:
            raise KeyError(f"Unknown task '{name}'.") from exc

    def names(self) -> list[str]:
        return list(self._tasks)

    def clear(self) -> None:
        """Reset the registry (used by tests)."""
        self._tasks.clear()


# Process-wide default registry.
registry = TaskRegistry()


def task(
    name: str,
    *,
    queue: Queue = Queue.MAINTENANCE,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    registry_: TaskRegistry | None = None,
) -> Callable[[TaskFunc], TaskFunc]:
    """Decorator registering a function as a task.

    Example::

        @task("ingestion.google_ads", queue=Queue.INGESTION)
        def run(tenant_id: str, date: str) -> None: ...
    """

    target = registry_ or registry

    def decorator(func: TaskFunc) -> TaskFunc:
        target.register(name, func, queue, max_attempts)
        return func

    return decorator

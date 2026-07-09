from __future__ import annotations

from app.core.queue import InMemoryBroker, Queue, TaskRegistry, make_idempotency_key, task


def _registry_with_counter() -> tuple[TaskRegistry, dict[str, int]]:
    reg = TaskRegistry()
    calls: dict[str, int] = {"n": 0}

    @task("demo.count", queue=Queue.MAINTENANCE, registry_=reg)
    def _count() -> None:
        calls["n"] += 1

    return reg, calls


def test_idempotency_key_is_order_independent() -> None:
    a = make_idempotency_key("t", {"x": 1, "y": 2})
    b = make_idempotency_key("t", {"y": 2, "x": 1})
    assert a == b


def test_enqueue_dedup_and_process_once() -> None:
    reg, calls = _registry_with_counter()
    broker = InMemoryBroker(registry_=reg)
    assert broker.enqueue("demo.count", idempotency_key="k1") is True
    assert broker.enqueue("demo.count", idempotency_key="k1") is False  # dedup
    assert broker.pending() == 1
    broker.process_all()
    assert calls["n"] == 1
    assert broker.pending() == 0


def test_failing_task_goes_to_dead_letter() -> None:
    reg = TaskRegistry()

    @task("demo.boom", queue=Queue.INGESTION, max_attempts=3, registry_=reg)
    def _boom() -> None:
        raise RuntimeError("boom")

    broker = InMemoryBroker(registry_=reg)
    broker.enqueue("demo.boom")
    broker.process_all()
    assert len(broker.dead_letter) == 1
    assert broker.dead_letter[0].attempts == 3
    assert broker.pending() == 0

from __future__ import annotations

import pytest

from app.core.queue import Queue, TaskRegistry, task
from app.core.queue.redis_broker import RedisBroker

fakeredis = pytest.importorskip("fakeredis")


@pytest.fixture()
def client():
    return fakeredis.FakeRedis(decode_responses=True)


def test_enqueue_dedup_and_process_once(client) -> None:
    reg = TaskRegistry()
    calls = {"n": 0}

    @task("demo.count", queue=Queue.MAINTENANCE, registry_=reg)
    def _count() -> None:
        calls["n"] += 1

    broker = RedisBroker(client=client, registry_=reg)
    assert broker.enqueue("demo.count", idempotency_key="k1") is True
    assert broker.enqueue("demo.count", idempotency_key="k1") is False
    assert broker.process_one([Queue.MAINTENANCE]) is True
    assert broker.process_one([Queue.MAINTENANCE]) is False  # empty now
    assert calls["n"] == 1
    assert client.llen("queue:maintenance") == 0
    assert client.llen("queue:maintenance:processing") == 0


def test_failing_task_dead_letters(client) -> None:
    reg = TaskRegistry()

    @task("demo.boom", queue=Queue.INGESTION, max_attempts=3, registry_=reg)
    def _boom() -> None:
        raise RuntimeError("boom")

    broker = RedisBroker(client=client, registry_=reg)
    broker.enqueue("demo.boom")
    for _ in range(10):
        if not broker.process_one([Queue.INGESTION]):
            break
    assert client.llen("queue:ingestion") == 0
    assert client.llen("queue:dead_letter") == 1


def test_recover_orphans(client) -> None:
    reg = TaskRegistry()

    @task("demo.noop", queue=Queue.AI, registry_=reg)
    def _noop() -> None:
        return None

    broker = RedisBroker(client=client, registry_=reg)
    # Simulate a message stuck in processing after a crash.
    orphan = (
        '{"id":"x","task":"demo.noop","payload":{},'
        '"queue":"ai","idempotency_key":null,"attempts":0}'
    )
    client.lpush("queue:ai:processing", orphan)
    assert broker.recover([Queue.AI]) == 1
    assert client.llen("queue:ai") == 1
    assert client.llen("queue:ai:processing") == 0

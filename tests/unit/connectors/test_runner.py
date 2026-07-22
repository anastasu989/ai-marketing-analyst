"""Pure unit tests for the connector runner (fake ports, no I/O)."""

from __future__ import annotations

import hashlib

from app.connectors.base import run_sync
from app.connectors.base.types import FetchContext, RawRecord, RawRef, SyncStats
from app.connectors.demo import DemoConnector


class _MemSink:
    """In-memory RawSink: dedup by content hash."""

    def __init__(self) -> None:
        self.seen: set[str] = set()

    def store(self, record: RawRecord) -> RawRef:
        digest = hashlib.sha256(record.content).hexdigest()
        deduped = digest in self.seen
        self.seen.add(digest)
        return RawRef(storage_key=f"k/{digest}", content_hash=digest, deduped=deduped)


class _MemJournal:
    def __init__(self) -> None:
        self.calls: list[tuple[str, SyncStats, str | None]] = []

    def start(self) -> object:
        return object()

    def finish(
        self, handle: object, *, status: str, stats: SyncStats, error: str | None = None
    ) -> None:
        self.calls.append((status, stats, error))


class _MemCursor:
    def __init__(self) -> None:
        self.current: dict[str, object] | None = None
        self.saved: list[dict[str, object]] = []

    def load(self) -> dict[str, object] | None:
        return self.current

    def save(self, cursor: dict[str, object]) -> None:
        self.current = cursor
        self.saved.append(cursor)


def _records() -> list[RawRecord]:
    return [RawRecord(content=b'{"id": 1}'), RawRecord(content=b'{"id": 2}')]


def test_run_sync_lands_and_updates_cursor() -> None:
    sink, journal, cursor = _MemSink(), _MemJournal(), _MemCursor()
    ctx = FetchContext(tenant_id="t1", source_id="s1")
    stats = run_sync(
        DemoConnector(_records()),
        raw_sink=sink,
        journal=journal,
        cursor_store=cursor,
        ctx=ctx,
    )
    assert (stats.fetched, stats.landed, stats.deduped, stats.loaded) == (2, 2, 0, 2)
    assert cursor.saved == [{"count": 2}]
    assert journal.calls and journal.calls[-1][0] == "success"


def test_run_sync_is_raw_idempotent() -> None:
    sink, journal, cursor = _MemSink(), _MemJournal(), _MemCursor()
    ctx = FetchContext(tenant_id="t1", source_id="s1")
    run_sync(
        DemoConnector(_records()),
        raw_sink=sink,
        journal=journal,
        cursor_store=cursor,
        ctx=ctx,
    )
    stats2 = run_sync(
        DemoConnector(_records()),
        raw_sink=sink,
        journal=journal,
        cursor_store=cursor,
        ctx=ctx,
    )
    assert (stats2.fetched, stats2.landed, stats2.deduped) == (2, 0, 2)

"""The sync orchestrator: pure, driven entirely through ports.

Flow: journal.start -> load cursor -> fetch -> land each raw (idempotent; skip
already-landed) -> normalize -> load -> save cursor -> journal.finish.
"""

from __future__ import annotations

from app.connectors.base.connector import Connector
from app.connectors.base.ports import CursorStore, RawSink, SyncJournal
from app.connectors.base.types import FetchContext, SyncStats
from app.core.observability import get_logger

logger = get_logger("app.connectors.runner")


def run_sync(
    connector: Connector,
    *,
    raw_sink: RawSink,
    journal: SyncJournal,
    cursor_store: CursorStore,
    ctx: FetchContext,
) -> SyncStats:
    stats = SyncStats()
    handle = journal.start()
    try:
        cursor = cursor_store.load()
        active = FetchContext(
            tenant_id=ctx.tenant_id,
            source_id=ctx.source_id,
            cursor=cursor,
            params=ctx.params,
        )
        for record in connector.fetch(active):
            stats.fetched += 1
            ref = raw_sink.store(record)
            if ref.deduped:
                stats.deduped += 1
                continue
            stats.landed += 1
            normalized = list(connector.normalize(record))
            connector.load(normalized, active)
            stats.loaded += len(normalized)
        new_cursor = connector.next_cursor(active)
        if new_cursor is not None:
            cursor_store.save(new_cursor)
        journal.finish(handle, status="success", stats=stats)
        logger.info("sync.done", extra=stats.as_dict())
    except Exception as exc:
        journal.finish(handle, status="failed", stats=stats, error=str(exc))
        logger.exception("sync.failed")
        raise
    return stats

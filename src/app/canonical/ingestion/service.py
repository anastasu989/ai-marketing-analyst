"""Ingestion service: wire the connector runner to DB + landing adapters."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.canonical.ingestion.adapters import (
    DataSourceCursorStore,
    DbSyncJournal,
    LandingRawSink,
)
from app.canonical.repositories import (
    DataSourceRepository,
    RawObjectRepository,
    SyncRunRepository,
)
from app.connectors.base import Connector, FetchContext, SyncStats, run_sync
from app.core.errors import NotFoundError
from app.core.queue import make_idempotency_key
from app.core.tenancy import require_tenant
from app.landing.store import LandingStore, get_landing_store


def run_source_sync(
    session: Session,
    *,
    source_id: uuid.UUID,
    connector: Connector,
    trigger: str = "manual",
    idempotency_key: str | None = None,
    store: LandingStore | None = None,
) -> SyncStats:
    """Run one sync for a source: create/reuse a sync_run, then orchestrate.

    Idempotency is enforced at two levels: the ``sync_run.idempotency_key``
    (a repeated key for an already-successful run short-circuits) and the raw
    manifest ``UNIQUE(tenant, source, content_hash)`` (repeated content dedups).
    Must be called inside an active tenant context.
    """
    tenant_id = require_tenant()
    sources = DataSourceRepository(session)
    if sources.get(source_id) is None:
        raise NotFoundError("data source not found")

    key = idempotency_key or make_idempotency_key(tenant_id, str(source_id), trigger)
    runs = SyncRunRepository(session)
    run, created = runs.create_or_get(
        source_id=source_id, trigger=trigger, idempotency_key=key
    )
    if not created and run.status == "success":
        recorded = run.stats or {}
        return SyncStats(
            fetched=int(recorded.get("fetched", 0)),
            landed=int(recorded.get("landed", 0)),
            deduped=int(recorded.get("deduped", 0)),
            loaded=int(recorded.get("loaded", 0)),
        )

    landing = store if store is not None else get_landing_store()
    sink = LandingRawSink(
        store=landing,
        raw_objects=RawObjectRepository(session),
        tenant_id=tenant_id,
        source_id=source_id,
        run_id=run.id,
    )
    journal = DbSyncJournal(runs=runs, run=run)
    cursor_store = DataSourceCursorStore(sources=sources, source_id=source_id)
    ctx = FetchContext(tenant_id=tenant_id, source_id=str(source_id))
    return run_sync(
        connector,
        raw_sink=sink,
        journal=journal,
        cursor_store=cursor_store,
        ctx=ctx,
    )

"""Adapters implementing the connector ports using the DB + landing store.

Lives in the canonical layer (which may import ``landing`` and ``connectors``),
so the connectors layer stays free of upward dependencies.
"""

from __future__ import annotations

import uuid

from app.canonical.models import SyncRun
from app.canonical.repositories import (
    DataSourceRepository,
    RawObjectRepository,
    SyncRunRepository,
)
from app.connectors.base.types import RawRecord, RawRef, SyncStats
from app.landing.store import LandingStore, content_hash, storage_key


class LandingRawSink:
    """RawSink: writes bytes to the landing store and upserts ``raw_object``."""

    def __init__(
        self,
        *,
        store: LandingStore,
        raw_objects: RawObjectRepository,
        tenant_id: str,
        source_id: uuid.UUID,
        run_id: int | None,
    ) -> None:
        self._store = store
        self._raw_objects = raw_objects
        self._tenant_id = tenant_id
        self._source_id = source_id
        self._run_id = run_id

    def store(self, record: RawRecord) -> RawRef:
        digest = content_hash(record.content)
        key = storage_key(
            tenant_id=self._tenant_id, source_id=str(self._source_id), digest=digest
        )
        _obj, created = self._raw_objects.upsert(
            source_id=self._source_id,
            storage_key=key,
            content_hash=digest,
            size_bytes=len(record.content),
            content_type=record.content_type,
            sync_run_id=self._run_id,
        )
        if created:
            self._store.put(key, record.content, content_type=record.content_type)
        return RawRef(storage_key=key, content_hash=digest, deduped=not created)


class DbSyncJournal:
    """SyncJournal backed by a pre-created ``sync_run`` row."""

    def __init__(self, *, runs: SyncRunRepository, run: SyncRun) -> None:
        self._runs = runs
        self._run = run

    def start(self) -> SyncRun:
        return self._run

    def finish(
        self, handle: object, *, status: str, stats: SyncStats, error: str | None = None
    ) -> None:
        self._runs.finish(self._run, status=status, stats=stats.as_dict(), error=error)


class DataSourceCursorStore:
    """CursorStore backed by ``data_source.cursor``."""

    def __init__(self, *, sources: DataSourceRepository, source_id: uuid.UUID) -> None:
        self._sources = sources
        self._source_id = source_id

    def load(self) -> dict[str, object] | None:
        source = self._sources.get(self._source_id)
        return source.cursor if source is not None else None

    def save(self, cursor: dict[str, object]) -> None:
        source = self._sources.get(self._source_id)
        if source is not None:
            source.cursor = cursor

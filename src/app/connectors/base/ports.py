"""Ports the connector runner depends on (dependency inversion).

Concrete adapters (DB + landing store) implement these in ``canonical.ingestion``.
Keeping them here lets the connectors layer stay at the bottom of the dependency
graph — it never imports ``landing`` or ``canonical``.
"""

from __future__ import annotations

from typing import Protocol

from app.connectors.base.types import RawRecord, RawRef, SyncStats


class RawSink(Protocol):
    """Persists a raw record idempotently (returns ``deduped=True`` if seen)."""

    def store(self, record: RawRecord) -> RawRef: ...


class SyncJournal(Protocol):
    """Records the lifecycle of a sync run. ``start`` returns an opaque handle."""

    def start(self) -> object: ...

    def finish(
        self, handle: object, *, status: str, stats: SyncStats, error: str | None = None
    ) -> None: ...


class CursorStore(Protocol):
    """Loads/saves the incremental cursor for a source."""

    def load(self) -> dict[str, object] | None: ...

    def save(self, cursor: dict[str, object]) -> None: ...

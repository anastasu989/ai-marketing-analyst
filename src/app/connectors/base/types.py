"""Value types for the connector contract (pure, no I/O)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class RawRecord:
    """A raw payload fetched from a source, before normalization."""

    content: bytes
    content_type: str = "application/json"
    external_id: str | None = None


@dataclass(frozen=True, slots=True)
class FetchContext:
    """Context passed to a connector's ``fetch`` for one sync."""

    tenant_id: str
    source_id: str
    cursor: dict[str, object] | None = None
    params: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class RawRef:
    """Result of landing a raw record."""

    storage_key: str
    content_hash: str
    deduped: bool


@dataclass(slots=True)
class SyncStats:
    """Counters accumulated over one sync run."""

    fetched: int = 0
    landed: int = 0
    deduped: int = 0
    loaded: int = 0

    def as_dict(self) -> dict[str, int]:
        return {
            "fetched": self.fetched,
            "landed": self.landed,
            "deduped": self.deduped,
            "loaded": self.loaded,
        }

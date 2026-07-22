"""Raw landing store.

S4 provides an in-process store — enough for the framework and its tests. The
persistent S3/MinIO-backed store is wired in S5 when real connectors fetch data.
The landing layer only stores bytes; the ``raw_object`` manifest (idempotency)
lives in the canonical layer.
"""

from __future__ import annotations

import hashlib
from typing import Protocol


class LandingStore(Protocol):
    def put(self, key: str, content: bytes, *, content_type: str) -> None: ...

    def get(self, key: str) -> bytes: ...

    def exists(self, key: str) -> bool: ...


def content_hash(content: bytes) -> str:
    """SHA-256 hex digest of the raw content (landing idempotency key)."""
    return hashlib.sha256(content).hexdigest()


def storage_key(*, tenant_id: str, source_id: str, digest: str) -> str:
    """Deterministic object key for a raw payload."""
    return f"raw/{tenant_id}/{source_id}/{digest}"


class InMemoryLandingStore:
    """In-process store for tests and the S4 skeleton."""

    def __init__(self) -> None:
        self._objects: dict[str, bytes] = {}

    def put(self, key: str, content: bytes, *, content_type: str) -> None:
        self._objects[key] = content

    def get(self, key: str) -> bytes:
        return self._objects[key]

    def exists(self, key: str) -> bool:
        return key in self._objects


_default_store: InMemoryLandingStore | None = None


def get_landing_store() -> LandingStore:
    """Return the process-wide landing store (in-memory in S4)."""
    global _default_store
    if _default_store is None:
        _default_store = InMemoryLandingStore()
    return _default_store

"""Unit tests for the landing store helpers and in-memory store."""

from __future__ import annotations

from app.landing import (
    InMemoryLandingStore,
    content_hash,
    get_landing_store,
    storage_key,
)


def test_content_hash_is_deterministic() -> None:
    assert content_hash(b"abc") == content_hash(b"abc")
    assert content_hash(b"abc") != content_hash(b"abd")


def test_storage_key_format() -> None:
    key = storage_key(tenant_id="t1", source_id="s1", digest="deadbeef")
    assert key == "raw/t1/s1/deadbeef"


def test_inmemory_store_put_get_exists() -> None:
    store = InMemoryLandingStore()
    assert not store.exists("k")
    store.put("k", b"data", content_type="application/json")
    assert store.exists("k")
    assert store.get("k") == b"data"


def test_get_landing_store_is_singleton() -> None:
    assert get_landing_store() is get_landing_store()

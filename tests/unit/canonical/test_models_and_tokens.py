"""Unit tests for the S3 domain model and link-token generation (no DB)."""

from __future__ import annotations

import hashlib

# Importing the repositories package transitively imports app.canonical.models,
# which registers all tables on Base.metadata.
from app.canonical.repositories import generate_link_token
from app.core.db import Base


def test_all_control_plane_tables_registered() -> None:
    tables = set(Base.metadata.tables)
    assert {"tenant", "app_user", "data_source", "link_token"} <= tables


def test_generate_link_token_hash_matches_plain() -> None:
    plain, token_hash = generate_link_token()
    assert token_hash == hashlib.sha256(plain.encode("utf-8")).hexdigest()
    assert len(plain) >= 32
    assert plain != token_hash


def test_generate_link_token_is_unique() -> None:
    a, _ = generate_link_token()
    b, _ = generate_link_token()
    assert a != b

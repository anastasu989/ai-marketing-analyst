"""Tenant-scoped repository for Telegram link tokens.

Only the SHA-256 hash of the token is stored; the plaintext is returned once at
issue time and never persisted.
"""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from app.canonical.models import LinkToken
from app.canonical.repositories.base import TenantScopedRepository

DEFAULT_TTL_HOURS = 24


def generate_link_token() -> tuple[str, str]:
    """Return ``(plaintext, sha256_hex_hash)`` for a fresh high-entropy token."""
    plain = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(plain.encode("utf-8")).hexdigest()
    return plain, token_hash


class LinkTokenRepository(TenantScopedRepository):
    def issue(
        self, *, user_id: uuid.UUID, ttl_hours: int = DEFAULT_TTL_HOURS
    ) -> tuple[str, LinkToken]:
        plain, token_hash = generate_link_token()
        token = LinkToken(
            tenant_id=self.tenant_id,
            user_id=user_id,
            token_hash=token_hash,
            expires_at=datetime.now(UTC) + timedelta(hours=ttl_hours),
        )
        self._session.add(token)
        self._session.flush()
        return plain, token

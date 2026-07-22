"""Tenant-scoped repository for raw landing manifests."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select

from app.canonical.models import RawObject
from app.canonical.repositories.base import TenantScopedRepository


class RawObjectRepository(TenantScopedRepository):
    def upsert(
        self,
        *,
        source_id: uuid.UUID,
        storage_key: str,
        content_hash: str,
        size_bytes: int,
        content_type: str,
        sync_run_id: int | None = None,
    ) -> tuple[RawObject, bool]:
        """Idempotent insert keyed by ``(tenant, source, content_hash)``.

        Returns ``(row, created)``; ``created=False`` means it was already landed.
        """
        stmt = select(RawObject).where(
            RawObject.tenant_id == self.tenant_id,
            RawObject.source_id == source_id,
            RawObject.content_hash == content_hash,
        )
        existing = self._session.scalar(stmt)
        if existing is not None:
            return existing, False
        obj = RawObject(
            tenant_id=self.tenant_id,
            source_id=source_id,
            sync_run_id=sync_run_id,
            storage_key=storage_key,
            content_hash=content_hash,
            size_bytes=size_bytes,
            content_type=content_type,
        )
        self._session.add(obj)
        self._session.flush()
        return obj, True

    def list(self, *, source_id: uuid.UUID) -> Sequence[RawObject]:
        stmt = (
            select(RawObject)
            .where(
                RawObject.tenant_id == self.tenant_id,
                RawObject.source_id == source_id,
            )
            .order_by(RawObject.created_at)
        )
        return self._session.scalars(stmt).all()

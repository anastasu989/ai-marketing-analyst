"""Tenant-scoped repository for sync runs."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select

from app.canonical.models import SyncRun
from app.canonical.repositories.base import TenantScopedRepository


class SyncRunRepository(TenantScopedRepository):
    def create(
        self,
        *,
        source_id: uuid.UUID,
        trigger: str = "manual",
        idempotency_key: str | None = None,
        period_start: date | None = None,
        period_end: date | None = None,
    ) -> SyncRun:
        run = SyncRun(
            tenant_id=self.tenant_id,
            source_id=source_id,
            trigger=trigger,
            idempotency_key=idempotency_key,
            period_start=period_start,
            period_end=period_end,
            status="running",
        )
        self._session.add(run)
        self._session.flush()
        return run

    def get_by_idempotency_key(self, key: str) -> SyncRun | None:
        stmt = select(SyncRun).where(
            SyncRun.tenant_id == self.tenant_id, SyncRun.idempotency_key == key
        )
        return self._session.scalar(stmt)

    def create_or_get(
        self,
        *,
        source_id: uuid.UUID,
        trigger: str = "manual",
        idempotency_key: str | None = None,
    ) -> tuple[SyncRun, bool]:
        """Return ``(run, created)``; reuses an existing run for a known key."""
        if idempotency_key is not None:
            existing = self.get_by_idempotency_key(idempotency_key)
            if existing is not None:
                return existing, False
        return (
            self.create(
                source_id=source_id, trigger=trigger, idempotency_key=idempotency_key
            ),
            True,
        )

    def finish(
        self,
        run: SyncRun,
        *,
        status: str,
        stats: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> SyncRun:
        run.status = status
        run.finished_at = datetime.now(UTC)
        if stats is not None:
            run.stats = stats
        if error is not None:
            run.error = error
        self._session.flush()
        return run

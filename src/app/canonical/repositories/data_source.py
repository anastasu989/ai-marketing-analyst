"""Tenant-scoped repository for data sources (model + repo in S3; API in S8)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import select

from app.canonical.models import DataSource
from app.canonical.repositories.base import TenantScopedRepository


class DataSourceRepository(TenantScopedRepository):
    def create(
        self,
        *,
        type: str,
        external_account_id: str | None = None,
        config: dict[str, Any] | None = None,
    ) -> DataSource:
        source = DataSource(
            tenant_id=self.tenant_id,
            type=type,
            external_account_id=external_account_id,
            config=config,
        )
        self._session.add(source)
        self._session.flush()
        return source

    def get(self, source_id: uuid.UUID) -> DataSource | None:
        stmt = select(DataSource).where(
            DataSource.id == source_id, DataSource.tenant_id == self.tenant_id
        )
        return self._session.scalar(stmt)

    def list(self) -> Sequence[DataSource]:
        stmt = (
            select(DataSource)
            .where(DataSource.tenant_id == self.tenant_id)
            .order_by(DataSource.created_at)
        )
        return self._session.scalars(stmt).all()

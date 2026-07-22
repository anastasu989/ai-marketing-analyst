"""Tenant registry repository (control-plane, not tenant-scoped)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.canonical.models import Tenant


class TenantRepository:
    """CRUD over the tenant registry. Used by the Admin API (superadmin path)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(
        self,
        *,
        name: str,
        default_timezone: str,
        currency: str,
        report_time_local: str | None = None,
        status: str = "trial",
    ) -> Tenant:
        tenant = Tenant(
            name=name,
            default_timezone=default_timezone,
            currency=currency,
            report_time_local=report_time_local,
            status=status,
        )
        self._session.add(tenant)
        self._session.flush()
        return tenant

    def get(self, tenant_id: uuid.UUID) -> Tenant | None:
        return self._session.get(Tenant, tenant_id)

    def list(self, *, limit: int = 50) -> Sequence[Tenant]:
        stmt = select(Tenant).order_by(Tenant.created_at).limit(limit)
        return self._session.scalars(stmt).all()

    def update(
        self,
        tenant: Tenant,
        *,
        default_timezone: str | None = None,
        currency: str | None = None,
        report_time_local: str | None = None,
        status: str | None = None,
    ) -> Tenant:
        if default_timezone is not None:
            tenant.default_timezone = default_timezone
        if currency is not None:
            tenant.currency = currency
        if report_time_local is not None:
            tenant.report_time_local = report_time_local
        if status is not None:
            tenant.status = status
        self._session.flush()
        return tenant

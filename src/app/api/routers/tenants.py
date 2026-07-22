"""Admin API — tenant registry (TD-05 §5.4)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends

from app.api.deps import require_admin
from app.api.schemas import TenantCreate, TenantList, TenantOut, TenantUpdate
from app.canonical.repositories import TenantRepository
from app.core.db import session_scope
from app.core.errors import NotFoundError

router = APIRouter(
    prefix="/v1/admin/tenants",
    tags=["admin:tenants"],
    dependencies=[Depends(require_admin)],
)


@router.post("", status_code=201, response_model=TenantOut)
def create_tenant(body: TenantCreate) -> TenantOut:
    with session_scope() as session:
        tenant = TenantRepository(session).create(
            name=body.name,
            default_timezone=body.default_timezone,
            currency=body.currency,
            report_time_local=body.report_time_local,
            status=body.status,
        )
        return TenantOut.model_validate(tenant)


@router.get("", response_model=TenantList)
def list_tenants() -> TenantList:
    with session_scope() as session:
        tenants = TenantRepository(session).list()
        return TenantList(items=[TenantOut.model_validate(t) for t in tenants])


@router.get("/{tenant_id}", response_model=TenantOut)
def get_tenant(tenant_id: uuid.UUID) -> TenantOut:
    with session_scope() as session:
        tenant = TenantRepository(session).get(tenant_id)
        if tenant is None:
            raise NotFoundError("tenant not found")
        return TenantOut.model_validate(tenant)


@router.patch("/{tenant_id}", response_model=TenantOut)
def update_tenant(tenant_id: uuid.UUID, body: TenantUpdate) -> TenantOut:
    with session_scope() as session:
        repo = TenantRepository(session)
        tenant = repo.get(tenant_id)
        if tenant is None:
            raise NotFoundError("tenant not found")
        tenant = repo.update(
            tenant,
            default_timezone=body.default_timezone,
            currency=body.currency,
            report_time_local=body.report_time_local,
            status=body.status,
        )
        return TenantOut.model_validate(tenant)

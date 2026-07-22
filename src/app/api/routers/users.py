"""Admin API — users and link tokens (TD-05 §5.5)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends

from app.api.deps import require_admin
from app.api.schemas import (
    LinkTokenOut,
    UserCreate,
    UserList,
    UserOut,
    UserUpdate,
    UserWithToken,
)
from app.canonical.models import AppUser
from app.canonical.repositories import (
    AppUserRepository,
    LinkTokenRepository,
    TenantRepository,
)
from app.core.db import session_scope, tenant_session_scope
from app.core.errors import NotFoundError

router = APIRouter(
    prefix="/v1/admin",
    tags=["admin:users"],
    dependencies=[Depends(require_admin)],
)


def _resolve_user_tenant(user_id: uuid.UUID) -> uuid.UUID:
    """Find which tenant a user belongs to (superadmin lookup by id)."""
    with session_scope() as session:
        user = session.get(AppUser, user_id)
        if user is None:
            raise NotFoundError("user not found")
        return user.tenant_id


@router.post(
    "/tenants/{tenant_id}/users", status_code=201, response_model=UserWithToken
)
def create_user(tenant_id: uuid.UUID, body: UserCreate) -> UserWithToken:
    with tenant_session_scope(str(tenant_id)) as session:
        if TenantRepository(session).get(tenant_id) is None:
            raise NotFoundError("tenant not found")
        user = AppUserRepository(session).create(
            role=body.role, display_name=body.display_name
        )
        plain, token = LinkTokenRepository(session).issue(user_id=user.id)
        return UserWithToken(
            user=UserOut.model_validate(user),
            link_token=plain,
            link_expires_at=token.expires_at,
        )


@router.get("/tenants/{tenant_id}/users", response_model=UserList)
def list_users(tenant_id: uuid.UUID) -> UserList:
    with tenant_session_scope(str(tenant_id)) as session:
        users = AppUserRepository(session).list()
        return UserList(items=[UserOut.model_validate(u) for u in users])


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: uuid.UUID, body: UserUpdate) -> UserOut:
    tenant_id = _resolve_user_tenant(user_id)
    with tenant_session_scope(str(tenant_id)) as session:
        repo = AppUserRepository(session)
        user = repo.get(user_id)
        if user is None:
            raise NotFoundError("user not found")
        user = repo.update(user, role=body.role, status=body.status)
        return UserOut.model_validate(user)


@router.post(
    "/users/{user_id}/link-token", status_code=201, response_model=LinkTokenOut
)
def reissue_link_token(user_id: uuid.UUID) -> LinkTokenOut:
    tenant_id = _resolve_user_tenant(user_id)
    with tenant_session_scope(str(tenant_id)) as session:
        if AppUserRepository(session).get(user_id) is None:
            raise NotFoundError("user not found")
        plain, token = LinkTokenRepository(session).issue(user_id=user_id)
        return LinkTokenOut(link_token=plain, link_expires_at=token.expires_at)

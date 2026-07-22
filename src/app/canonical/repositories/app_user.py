"""Tenant-scoped repository for app users."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select

from app.canonical.models import AppUser
from app.canonical.repositories.base import TenantScopedRepository


class AppUserRepository(TenantScopedRepository):
    def create(self, *, role: str, display_name: str | None = None) -> AppUser:
        user = AppUser(tenant_id=self.tenant_id, role=role, display_name=display_name)
        self._session.add(user)
        self._session.flush()
        return user

    def get(self, user_id: uuid.UUID) -> AppUser | None:
        stmt = select(AppUser).where(
            AppUser.id == user_id, AppUser.tenant_id == self.tenant_id
        )
        return self._session.scalar(stmt)

    def list(self) -> Sequence[AppUser]:
        stmt = (
            select(AppUser)
            .where(AppUser.tenant_id == self.tenant_id)
            .order_by(AppUser.created_at)
        )
        return self._session.scalars(stmt).all()

    def update(
        self, user: AppUser, *, role: str | None = None, status: str | None = None
    ) -> AppUser:
        if role is not None:
            user.role = role
        if status is not None:
            user.status = status
        self._session.flush()
        return user

"""Repository base with the app-level Tenant Guard.

The tenant id is always resolved from the trusted request/task context via
``require_tenant()`` — never accepted from the caller. Every tenant-scoped
repository filters and stamps ``tenant_id`` with this value, which guarantees
isolation at the application layer regardless of the database role (and
complements DB-level RLS from migration 0002).
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.tenancy import require_tenant


class TenantScopedRepository:
    """Base for repositories over tenant-scoped tables."""

    def __init__(self, session: Session) -> None:
        self._session = session

    @property
    def tenant_id(self) -> uuid.UUID:
        """The active tenant id from the trusted context (fail-closed)."""
        return uuid.UUID(require_tenant())

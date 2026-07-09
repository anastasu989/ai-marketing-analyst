"""Session scopes.

Two transaction scopes:

* :func:`session_scope` — a plain transaction with no tenant binding, for system
  / cross-tenant / migration-time work.
* :func:`tenant_session_scope` — a **tenant-scoped** transaction that sets the
  RLS GUC ``app.tenant_id`` from the tenant context and **fails closed** if no
  tenant is bound. This is the runtime half of the RLS mechanism (TD-04 §4.0.1);
  the policies themselves are created with the tables in S3.

The GUC is set via ``set_config('app.tenant_id', :tid, true)`` — the parameter-
safe, transaction-local (``is_local=true``) equivalent of ``SET LOCAL``.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.core.db.engine import get_engine
from app.core.tenancy import require_tenant


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Return the process-wide session factory."""
    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        expire_on_commit=False,
        future=True,
    )


@contextmanager
def session_scope() -> Iterator[Session]:
    """A plain transactional session (no tenant GUC). Commits on success."""
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@contextmanager
def tenant_session_scope() -> Iterator[Session]:
    """A tenant-scoped transactional session.

    Sets ``app.tenant_id`` for RLS from the current tenant context. Raises
    :class:`~app.core.errors.TenantMissingError` (fail-closed) if no tenant is
    bound, so a forgotten tenant context can never widen data access.
    """
    tenant_id = require_tenant()
    session = get_session_factory()()
    try:
        session.execute(
            text("SELECT set_config('app.tenant_id', :tid, true)"),
            {"tid": tenant_id},
        )
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text

from app.core.db import get_engine, session_scope, tenant_session_scope
from app.core.errors import TenantMissingError
from app.core.tenancy import tenant_context


@pytest.fixture(scope="module")
def _require_db() -> None:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        pytest.skip("No database available (set DATABASE_URL and run migrations).")


def test_session_scope_runs(_require_db: None) -> None:
    with session_scope() as session:
        assert session.execute(text("SELECT 1")).scalar_one() == 1


def test_tenant_session_sets_rls_guc(_require_db: None) -> None:
    tid = str(uuid.uuid4())
    with tenant_context(tid), tenant_session_scope() as session:
        got = session.execute(text("SELECT current_setting('app.tenant_id', true)")).scalar_one()
        assert got == tid


def test_tenant_session_fails_closed(_require_db: None) -> None:
    with pytest.raises(TenantMissingError), tenant_session_scope():
        pass

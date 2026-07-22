"""Integration tests: repository tenant guard and DB-level RLS enforcement."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text

from app.canonical.repositories import AppUserRepository, TenantRepository
from app.core.db import get_engine, session_scope, tenant_session_scope
from app.core.errors import TenantMissingError
from tests.integration.dbutil import requires_db

pytestmark = requires_db


def _new_tenant() -> uuid.UUID:
    with session_scope() as session:
        tenant = TenantRepository(session).create(
            name=f"RT-{uuid.uuid4().hex[:8]}",
            default_timezone="UTC",
            currency="USD",
        )
        return tenant.id


def _delete_tenants(*tenant_ids: uuid.UUID) -> None:
    with session_scope() as session:
        session.execute(
            text("DELETE FROM tenant WHERE id = ANY(:ids)"),
            {"ids": list(tenant_ids)},
        )


def test_repository_scopes_and_guards() -> None:
    tid = _new_tenant()
    other = _new_tenant()
    try:
        with tenant_session_scope(str(tid)) as session:
            user = AppUserRepository(session).create(role="owner", display_name="O")
            uid = user.id
            assert user.tenant_id == tid

        with tenant_session_scope(str(tid)) as session:
            repo = AppUserRepository(session)
            assert repo.get(uid) is not None
            assert any(u.id == uid for u in repo.list())

        # Cross-tenant get returns nothing (app-level guard filters by tenant).
        with tenant_session_scope(str(other)) as session:
            assert AppUserRepository(session).get(uid) is None

        # Fail-closed: no tenant context -> guard raises.
        with session_scope() as session, pytest.raises(TenantMissingError):
            AppUserRepository(session).list()
    finally:
        _delete_tenants(tid, other)


def test_rls_blocks_cross_tenant_for_runtime_role() -> None:
    """RLS policies isolate tenants for the non-superuser runtime role app_rt."""
    a, b = uuid.uuid4(), uuid.uuid4()
    ua, ub = uuid.uuid4(), uuid.uuid4()
    engine = get_engine()
    with engine.connect() as conn:
        trans = conn.begin()
        try:
            # As superuser: seed two tenants and one user each.
            for tid in (a, b):
                conn.execute(
                    text(
                        "INSERT INTO tenant (id,name,default_timezone,currency,status) "
                        "VALUES (:id,'X','UTC','USD','trial')"
                    ),
                    {"id": tid},
                )
            for uid, tid in ((ua, a), (ub, b)):
                conn.execute(
                    text(
                        "INSERT INTO app_user (id,tenant_id,role,status) "
                        "VALUES (:id,:t,'owner','active')"
                    ),
                    {"id": uid, "t": tid},
                )

            # Switch to the non-superuser runtime role so RLS is enforced.
            conn.execute(text("SET LOCAL ROLE app_rt"))
            conn.execute(
                text("SELECT set_config('app.tenant_id', :t, true)"), {"t": str(a)}
            )
            visible = conn.execute(text("SELECT tenant_id FROM app_user")).scalars().all()
            assert visible and all(t == a for t in visible)

            hidden = conn.execute(
                text("SELECT count(*) FROM app_user WHERE id = :u"), {"u": ub}
            ).scalar_one()
            assert hidden == 0

            # No/foreign tenant context -> nothing visible (fail-closed).
            conn.execute(
                text("SELECT set_config('app.tenant_id', :t, true)"),
                {"t": str(uuid.uuid4())},
            )
            none_visible = conn.execute(text("SELECT count(*) FROM app_user")).scalar_one()
            assert none_visible == 0
        finally:
            trans.rollback()  # discards seed data and resets SET LOCAL ROLE

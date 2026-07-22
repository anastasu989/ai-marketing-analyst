"""Integration test: the ingestion service against a live database."""

from __future__ import annotations

import uuid

from sqlalchemy import text

from app.canonical.ingestion import run_source_sync
from app.canonical.repositories import (
    DataSourceRepository,
    RawObjectRepository,
    SyncRunRepository,
    TenantRepository,
)
from app.connectors.base.types import RawRecord
from app.connectors.demo import DemoConnector
from app.core.db import session_scope, tenant_session_scope
from tests.integration.dbutil import requires_db

pytestmark = requires_db


def _fixture() -> list[RawRecord]:
    return [RawRecord(content=b'{"id": 1}'), RawRecord(content=b'{"id": 2}')]


def test_ingestion_idempotent_updates_cursor_and_run() -> None:
    with session_scope() as session:
        tenant = TenantRepository(session).create(
            name=f"ING-{uuid.uuid4().hex[:8]}",
            default_timezone="UTC",
            currency="USD",
        )
        tenant_id = tenant.id

    try:
        with tenant_session_scope(str(tenant_id)) as session:
            source = DataSourceRepository(session).create(
                type="tilda", external_account_id="acct-1"
            )
            source_id = source.id

        # First sync: two records landed, cursor + sync_run recorded.
        with tenant_session_scope(str(tenant_id)) as session:
            stats = run_source_sync(
                session,
                source_id=source_id,
                connector=DemoConnector(_fixture()),
                idempotency_key="k1",
            )
            assert (stats.fetched, stats.landed, stats.deduped) == (2, 2, 0)

        with tenant_session_scope(str(tenant_id)) as session:
            assert len(RawObjectRepository(session).list(source_id=source_id)) == 2
            reloaded = DataSourceRepository(session).get(source_id)
            assert reloaded is not None
            assert reloaded.cursor == {"count": 2}
            run = SyncRunRepository(session).get_by_idempotency_key("k1")
            assert run is not None
            assert run.status == "success"
            assert run.stats is not None and run.stats["landed"] == 2

        # Second sync, different run key, same content -> raw-level dedup.
        with tenant_session_scope(str(tenant_id)) as session:
            stats2 = run_source_sync(
                session,
                source_id=source_id,
                connector=DemoConnector(_fixture()),
                idempotency_key="k2",
            )
            assert (stats2.landed, stats2.deduped) == (0, 2)

        with tenant_session_scope(str(tenant_id)) as session:
            assert len(RawObjectRepository(session).list(source_id=source_id)) == 2

        # Same run key as the first, already successful -> short-circuits.
        with tenant_session_scope(str(tenant_id)) as session:
            stats3 = run_source_sync(
                session,
                source_id=source_id,
                connector=DemoConnector(_fixture()),
                idempotency_key="k1",
            )
            assert (stats3.fetched, stats3.landed) == (2, 2)
    finally:
        with session_scope() as session:
            session.execute(
                text("DELETE FROM tenant WHERE id = :id"), {"id": tenant_id}
            )

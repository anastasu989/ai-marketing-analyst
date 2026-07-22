"""Ingestion task: resolve the connector for a source and run one sync.

Registered on ``Queue.INGESTION``. Real connectors register in the connector
registry from S5+, so this handler becomes fully exercisable then.
"""

from __future__ import annotations

import uuid

from app.canonical.ingestion.service import run_source_sync
from app.canonical.repositories import DataSourceRepository
from app.connectors.registry import get_connector
from app.core.db import tenant_session_scope
from app.core.errors import NotFoundError
from app.core.queue import Queue, task


@task("ingestion.sync_source", queue=Queue.INGESTION)
def sync_source(tenant_id: str, source_id: str, trigger: str = "manual") -> None:
    with tenant_session_scope(tenant_id) as session:
        source = DataSourceRepository(session).get(uuid.UUID(source_id))
        if source is None:
            raise NotFoundError("data source not found")
        connector = get_connector(source.type)
        run_source_sync(
            session,
            source_id=uuid.UUID(source_id),
            connector=connector,
            trigger=trigger,
        )

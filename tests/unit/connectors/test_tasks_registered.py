"""The ingestion task registers itself on the process-wide registry."""

from __future__ import annotations

import importlib

from app.core.queue import registry


def test_ingestion_task_registered() -> None:
    importlib.import_module("app.canonical.ingestion.tasks")
    assert "ingestion.sync_source" in registry.names()

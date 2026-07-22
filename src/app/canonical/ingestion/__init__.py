"""Ingestion orchestration (service + queue tasks) over connectors + landing."""

from app.canonical.ingestion.service import run_source_sync

__all__ = ["run_source_sync"]

"""SQLAlchemy engine construction.

Synchronous engine (psycopg 3 driver) shared by the ``api`` and ``worker``
processes. A single synchronous stack keeps transaction and RLS handling simple
across process types (see S2 decisions in the changelog).
"""

from __future__ import annotations

from functools import lru_cache

from sqlalchemy import Engine, create_engine

from app.core.config import get_settings


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Return the process-wide SQLAlchemy engine."""
    settings = get_settings()
    return create_engine(
        settings.database_url,
        pool_pre_ping=True,
        future=True,
    )

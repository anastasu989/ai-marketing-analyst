"""Database availability helper for integration tests."""

from __future__ import annotations

import pytest
from sqlalchemy import text

from app.core.db import get_engine


def db_available() -> bool:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


# Apply at module level in tests that need a live database.
requires_db = pytest.mark.skipif(not db_available(), reason="database not available")

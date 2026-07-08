"""Shared pytest fixtures.

Minimal in S1. Test DB / Redis / fake external APIs fixtures are added from S2/S4.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main_api import app


@pytest.fixture()
def api_client() -> TestClient:
    """A TestClient for the API process."""
    return TestClient(app)

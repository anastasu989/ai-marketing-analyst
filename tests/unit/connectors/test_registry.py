"""Unit tests for the connector registry."""

from __future__ import annotations

import pytest

from app.connectors.base import Connector
from app.connectors.demo import DemoConnector
from app.connectors.registry import get_connector, register, registered_types


def test_register_and_get_connector() -> None:
    register("demo-test", lambda: DemoConnector([]))
    conn = get_connector("demo-test")
    assert isinstance(conn, Connector)
    assert conn.source_type == "demo"
    assert "demo-test" in registered_types()


def test_get_unknown_connector_raises() -> None:
    with pytest.raises(KeyError):
        get_connector("does-not-exist")

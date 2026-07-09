"""Smoke tests for the S1 scaffold.

Verify that the skeleton is wired correctly: packages import, the API starts and
answers health/readiness probes, the trace id propagates, and structured logging
works.
"""

from __future__ import annotations

import importlib
import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.config.constants import PROCESS_TYPES, REQUEST_ID_HEADER
from app.core.observability import (
    configure_logging,
    get_logger,
    get_trace_id,
    new_trace_id,
    set_trace_id,
)

LAYER_PACKAGES = [
    "app.connectors",
    "app.landing",
    "app.canonical",
    "app.analytics",
    "app.marts",
    "app.tools",
    "app.ai",
    "app.reports",
    "app.scheduler",
    "app.telegram",
    "app.api",
    "app.core",
]

ENTRYPOINTS = [
    "app.main_api",
    "app.main_worker",
    "app.main_scheduler",
    "app.main_telegram",
]


@pytest.mark.parametrize("module_name", LAYER_PACKAGES + ENTRYPOINTS)
def test_modules_import(module_name: str) -> None:
    """Every layer package and entrypoint imports cleanly."""
    assert importlib.import_module(module_name) is not None


def test_settings_load() -> None:
    settings = get_settings()
    assert settings.service_name
    assert settings.app_env in {"dev", "staging", "prod"}


def test_healthz(api_client: TestClient) -> None:
    resp = api_client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_readyz_ready(api_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main_api._check_db", lambda: True)
    monkeypatch.setattr("app.main_api.redis_ping", lambda: True)
    resp = api_client.get("/readyz")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ready"


def test_readyz_not_ready_when_dependency_down(
    api_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.main_api._check_db", lambda: False)
    monkeypatch.setattr("app.main_api.redis_ping", lambda: True)
    resp = api_client.get("/readyz")
    assert resp.status_code == 503
    body = resp.json()
    assert body["status"] == "not_ready"
    assert body["checks"]["db"] is False


def test_trace_id_roundtrips_via_header(api_client: TestClient) -> None:
    trace = new_trace_id()
    resp = api_client.get("/healthz", headers={REQUEST_ID_HEADER: trace})
    assert resp.headers.get(REQUEST_ID_HEADER) == trace


def test_trace_id_generated_when_absent(api_client: TestClient) -> None:
    resp = api_client.get("/healthz")
    assert resp.headers.get(REQUEST_ID_HEADER)


def test_structured_logging_includes_trace_id(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(level="INFO", service_name="test-svc", console=False)
    set_trace_id("trace-123")
    try:
        get_logger("app.test").info("hello", extra={"foo": "bar"})
    finally:
        set_trace_id(None)
    line = capsys.readouterr().out.strip().splitlines()[-1]
    payload = json.loads(line)
    assert payload["message"] == "hello"
    assert payload["trace_id"] == "trace-123"
    assert payload["service"] == "test-svc"
    assert payload["foo"] == "bar"
    # reset logging so other tests are unaffected
    logging.getLogger().handlers.clear()


def test_process_types_constant() -> None:
    assert PROCESS_TYPES == ("api", "worker", "scheduler", "telegram")


def test_trace_id_context_isolation() -> None:
    assert get_trace_id() is None
    set_trace_id("x")
    assert get_trace_id() == "x"
    set_trace_id(None)
    assert get_trace_id() is None

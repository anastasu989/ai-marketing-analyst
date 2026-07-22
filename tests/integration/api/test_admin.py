"""Integration tests for the Admin API (tenants, users, link tokens)."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.db import session_scope
from app.main_api import app
from tests.integration.dbutil import requires_db

pytestmark = requires_db

client = TestClient(app)

_TENANT_BODY = {
    "name": "Acme",
    "default_timezone": "Asia/Almaty",
    "currency": "KZT",
}


def _delete_tenant(tenant_id: str) -> None:
    with session_scope() as session:
        session.execute(
            text("DELETE FROM tenant WHERE id = :id"), {"id": uuid.UUID(tenant_id)}
        )


def test_admin_requires_bearer_token() -> None:
    resp = client.post("/v1/admin/tenants", json=_TENANT_BODY)
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "unauthorized"


def test_tenant_and_user_lifecycle(admin_headers: dict[str, str]) -> None:
    created = client.post("/v1/admin/tenants", headers=admin_headers, json=_TENANT_BODY)
    assert created.status_code == 201
    tenant_id = created.json()["id"]
    try:
        assert (
            client.get(f"/v1/admin/tenants/{tenant_id}", headers=admin_headers).status_code
            == 200
        )

        made = client.post(
            f"/v1/admin/tenants/{tenant_id}/users",
            headers=admin_headers,
            json={"role": "owner", "display_name": "Owner"},
        )
        assert made.status_code == 201
        payload = made.json()
        assert payload["link_token"]
        assert payload["user"]["role"] == "owner"
        user_id = payload["user"]["id"]

        listed = client.get(
            f"/v1/admin/tenants/{tenant_id}/users", headers=admin_headers
        )
        assert any(u["id"] == user_id for u in listed.json()["items"])

        # Reserved role is rejected by the schema.
        rejected = client.post(
            f"/v1/admin/tenants/{tenant_id}/users",
            headers=admin_headers,
            json={"role": "analyst"},
        )
        assert rejected.status_code == 422

        patched = client.patch(
            f"/v1/admin/users/{user_id}",
            headers=admin_headers,
            json={"status": "disabled"},
        )
        assert patched.status_code == 200
        assert patched.json()["status"] == "disabled"

        reissued = client.post(
            f"/v1/admin/users/{user_id}/link-token", headers=admin_headers
        )
        assert reissued.status_code == 201
        assert reissued.json()["link_token"]
    finally:
        _delete_tenant(tenant_id)


def test_get_missing_tenant_returns_404(admin_headers: dict[str, str]) -> None:
    resp = client.get(f"/v1/admin/tenants/{uuid.uuid4()}", headers=admin_headers)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "not_found"

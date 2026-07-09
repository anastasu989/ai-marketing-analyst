from __future__ import annotations

import pytest

from app.core.errors import TenantMissingError
from app.core.tenancy import (
    get_tenant_id,
    require_tenant,
    reset_tenant_id,
    set_tenant_id,
    tenant_context,
)


def test_default_is_none() -> None:
    assert get_tenant_id() is None


def test_set_and_get() -> None:
    token = set_tenant_id("tnt-1")
    try:
        assert get_tenant_id() == "tnt-1"
    finally:
        reset_tenant_id(token)
    assert get_tenant_id() is None


def test_context_manager_restores() -> None:
    assert get_tenant_id() is None
    with tenant_context("tnt-abc"):
        assert get_tenant_id() == "tnt-abc"
    assert get_tenant_id() is None


def test_require_tenant_raises_when_absent() -> None:
    with pytest.raises(TenantMissingError):
        require_tenant()


def test_require_tenant_returns_when_present() -> None:
    with tenant_context("tnt-xyz"):
        assert require_tenant() == "tnt-xyz"

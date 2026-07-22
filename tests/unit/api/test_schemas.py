"""Unit tests for Admin API schema validation (no DB)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.api.schemas import TenantCreate, UserCreate, UserUpdate


def test_user_create_accepts_mvp_roles() -> None:
    assert UserCreate(role="owner").role == "owner"
    assert UserCreate(role="manager", display_name="Ann").display_name == "Ann"


def test_user_create_rejects_reserved_analyst_role() -> None:
    with pytest.raises(ValidationError):
        UserCreate(role="analyst")  # type: ignore[arg-type]


def test_user_update_optional_fields() -> None:
    upd = UserUpdate()
    assert upd.role is None and upd.status is None
    assert UserUpdate(status="disabled").status == "disabled"


def test_tenant_create_requires_valid_currency_length() -> None:
    ok = TenantCreate(name="Acme", default_timezone="Asia/Almaty", currency="KZT")
    assert ok.currency == "KZT"
    with pytest.raises(ValidationError):
        TenantCreate(name="Acme", default_timezone="Asia/Almaty", currency="KZTX")

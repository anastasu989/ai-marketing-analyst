"""Request/response schemas for the Admin API."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.canonical.models.enums import TenantStatus

# --- Tenants ----------------------------------------------------------------


class TenantCreate(BaseModel):
    name: str = Field(min_length=1)
    default_timezone: str = Field(min_length=1)
    currency: str = Field(min_length=3, max_length=3)
    report_time_local: str | None = None
    status: TenantStatus = TenantStatus.TRIAL


class TenantUpdate(BaseModel):
    default_timezone: str | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    report_time_local: str | None = None
    status: TenantStatus | None = None


class TenantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    default_timezone: str
    currency: str
    report_time_local: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class TenantList(BaseModel):
    items: list[TenantOut]


# --- Users ------------------------------------------------------------------

# MVP-assignable roles only (analyst is reserved and rejected at the schema).
MvpRole = Literal["owner", "manager"]


class UserCreate(BaseModel):
    display_name: str | None = None
    role: MvpRole


class UserUpdate(BaseModel):
    role: MvpRole | None = None
    status: Literal["active", "disabled"] | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    telegram_user_id: int | None
    display_name: str | None
    role: str
    status: str
    created_at: datetime
    updated_at: datetime


class UserList(BaseModel):
    items: list[UserOut]


class LinkTokenOut(BaseModel):
    link_token: str
    link_expires_at: datetime


class UserWithToken(BaseModel):
    user: UserOut
    link_token: str
    link_expires_at: datetime

"""Enumerations for control-plane entities (stored as text + CHECK in DB)."""

from __future__ import annotations

from enum import StrEnum


class TenantStatus(StrEnum):
    TRIAL = "trial"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"


class UserRole(StrEnum):
    OWNER = "owner"
    MANAGER = "manager"
    # Reserved (Architecture v1.0 D20): declared but NOT assigned in MVP.
    ANALYST = "analyst"


class UserStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"


class DataSourceType(StrEnum):
    GOOGLE_ADS = "google_ads"
    GA4 = "ga4"
    TILDA = "tilda"


class DataSourceStatus(StrEnum):
    PENDING = "pending"
    CONNECTED = "connected"
    ERROR = "error"
    DISCONNECTED = "disconnected"


class SourceHealth(StrEnum):
    OK = "ok"
    DEGRADED = "degraded"
    FAILING = "failing"
    DISCONNECTED = "disconnected"
    UNKNOWN = "unknown"


# MVP-assignable roles (analyst is reserved and rejected by the Admin API).
MVP_USER_ROLES: tuple[str, ...] = (UserRole.OWNER, UserRole.MANAGER)

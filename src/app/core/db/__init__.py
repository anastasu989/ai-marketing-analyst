"""Database access: declarative base, engine, and session scopes."""

from app.core.db.base import (
    Base,
    BigIntPrimaryKeyMixin,
    TenantMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from app.core.db.engine import get_engine
from app.core.db.session import (
    get_session_factory,
    session_scope,
    tenant_session_scope,
)

__all__ = [
    "Base",
    "BigIntPrimaryKeyMixin",
    "TenantMixin",
    "TimestampMixin",
    "UUIDPrimaryKeyMixin",
    "get_engine",
    "get_session_factory",
    "session_scope",
    "tenant_session_scope",
]

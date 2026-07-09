"""Declarative base and shared column mixins.

The mixins encode the conventions from TD-04: UUID or BigInt surrogate keys,
``created_at``/``updated_at`` timestamps, and the ubiquitous ``tenant_id``.
Domain models (from S3) compose these mixins; S2 only defines them plus the
metadata object Alembic targets.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all ORM models. ``Base.metadata`` is Alembic's target."""


class UUIDPrimaryKeyMixin:
    """UUID surrogate primary key (for low-volume / externally referenced tables)."""

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )


class BigIntPrimaryKeyMixin:
    """BigInt identity primary key (for high-volume fact / log tables)."""

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)


class TimestampMixin:
    """``created_at`` / ``updated_at`` managed by the database."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class TenantMixin:
    """The ubiquitous ``tenant_id`` (indexed). RLS policies key off this column."""

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )

"""DataSource: a connected data provider (Google Ads / GA4 / Tilda) for a tenant.

S3 introduces the table, model and repository. The connect/OAuth API lands in S8.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, TimestampMixin, UUIDPrimaryKeyMixin


class DataSource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "data_source"
    __table_args__ = (
        CheckConstraint(
            "type IN ('google_ads','ga4','tilda')", name="ck_data_source_type"
        ),
        CheckConstraint(
            "status IN ('pending','connected','error','disconnected')",
            name="ck_data_source_status",
        ),
        CheckConstraint(
            "health IN ('ok','degraded','failing','disconnected','unknown')",
            name="ck_data_source_health",
        ),
        UniqueConstraint(
            "tenant_id", "type", "external_account_id", name="uq_data_source_identity"
        ),
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenant.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[str] = mapped_column(String, nullable=False)
    external_account_id: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(
        String, nullable=False, default="pending", server_default="pending"
    )
    health: Mapped[str] = mapped_column(
        String, nullable=False, default="unknown", server_default="unknown"
    )
    # Reference to the secret in the Secrets Manager (never the secret itself).
    secret_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    config: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    cursor: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    last_sync_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

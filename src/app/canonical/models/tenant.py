"""Tenant: the control-plane registry entry for a customer."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Tenant(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tenant"
    __table_args__ = (
        CheckConstraint(
            "status IN ('trial','active','suspended','cancelled')",
            name="ck_tenant_status",
        ),
    )

    name: Mapped[str] = mapped_column(String, nullable=False)
    default_timezone: Mapped[str] = mapped_column(String, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    report_time_local: Mapped[str | None] = mapped_column(String(5), nullable=True)
    status: Mapped[str] = mapped_column(
        String, nullable=False, default="trial", server_default="trial"
    )

"""control plane: tenant, app_user, data_source, link_token + RLS

Revision ID: 0002_control_plane
Revises: 0001_baseline
Create Date: 2026-07-09
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_control_plane"
down_revision: str | None = "0001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TENANT_SCOPED = ("app_user", "data_source", "link_token")


def _timestamps() -> tuple[sa.Column[sa.DateTime], sa.Column[sa.DateTime]]:
    return (
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )


def upgrade() -> None:
    # --- tenant -------------------------------------------------------------
    op.create_table(
        "tenant",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("default_timezone", sa.String(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("report_time_local", sa.String(length=5), nullable=True),
        sa.Column("status", sa.String(), nullable=False, server_default="trial"),
        *_timestamps(),
        sa.CheckConstraint(
            "status IN ('trial','active','suspended','cancelled')",
            name="ck_tenant_status",
        ),
    )

    # --- app_user -----------------------------------------------------------
    op.create_table(
        "app_user",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenant.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("telegram_user_id", sa.BigInteger(), nullable=True),
        sa.Column("display_name", sa.String(), nullable=True),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="active"),
        *_timestamps(),
        sa.CheckConstraint("role IN ('owner','manager','analyst')", name="ck_app_user_role"),
        sa.CheckConstraint("status IN ('active','disabled')", name="ck_app_user_status"),
        sa.UniqueConstraint("telegram_user_id", name="uq_app_user_telegram_user_id"),
    )
    op.create_index("ix_app_user_tenant_id", "app_user", ["tenant_id"])

    # --- data_source --------------------------------------------------------
    op.create_table(
        "data_source",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenant.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("type", sa.String(), nullable=False),
        sa.Column("external_account_id", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=False, server_default="pending"),
        sa.Column("health", sa.String(), nullable=False, server_default="unknown"),
        sa.Column("secret_ref", sa.String(), nullable=True),
        sa.Column("config", postgresql.JSONB(), nullable=True),
        sa.Column("cursor", postgresql.JSONB(), nullable=True),
        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "type IN ('google_ads','ga4','tilda')", name="ck_data_source_type"
        ),
        sa.CheckConstraint(
            "status IN ('pending','connected','error','disconnected')",
            name="ck_data_source_status",
        ),
        sa.CheckConstraint(
            "health IN ('ok','degraded','failing','disconnected','unknown')",
            name="ck_data_source_health",
        ),
        sa.UniqueConstraint(
            "tenant_id", "type", "external_account_id", name="uq_data_source_identity"
        ),
    )
    op.create_index("ix_data_source_tenant_id", "data_source", ["tenant_id"])

    # --- link_token ---------------------------------------------------------
    op.create_table(
        "link_token",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenant.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("app_user.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.UniqueConstraint("token_hash", name="uq_link_token_hash"),
    )
    op.create_index("ix_link_token_tenant_id", "link_token", ["tenant_id"])
    op.create_index("ix_link_token_tenant_user", "link_token", ["tenant_id", "user_id"])
    op.create_index("ix_link_token_expires_at", "link_token", ["expires_at"])

    # --- Row Level Security (Architecture v1.0 D14, TD-04 §4.0.1) -----------
    # Non-superuser runtime role for which RLS is enforced (NOLOGIN group role;
    # a login role member of it is used in production).
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_rt') THEN
                CREATE ROLE app_rt NOLOGIN NOSUPERUSER;
            END IF;
        END
        $$;
        """
    )
    op.execute("GRANT USAGE ON SCHEMA public TO app_rt")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON "
        "tenant, app_user, data_source, link_token TO app_rt"
    )

    # Tenant table: a row is visible only for its own tenant context.
    op.execute("ALTER TABLE tenant ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE tenant FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY tenant_self ON tenant "
        "USING (id = current_setting('app.tenant_id', true)::uuid)"
    )

    # Tenant-scoped tables: rows are visible/writable only for the active tenant.
    for table in _TENANT_SCOPED:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {table} "
            "USING (tenant_id = current_setting('app.tenant_id', true)::uuid) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid)"
        )


def downgrade() -> None:
    op.drop_table("link_token")
    op.drop_table("data_source")
    op.drop_table("app_user")
    op.drop_table("tenant")
    # Dropping the tables removed table-level grants and policies; clean up the role.
    op.execute("REVOKE USAGE ON SCHEMA public FROM app_rt")
    op.execute("DROP ROLE IF EXISTS app_rt")

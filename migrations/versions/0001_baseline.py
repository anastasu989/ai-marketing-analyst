"""baseline: enable required extensions

Revision ID: 0001_baseline
Revises:
Create Date: 2026-07-08

The first migration establishes the Alembic version table and enables the
``pgcrypto`` extension (used later for hashing, e.g. link-token hashes). It is
idempotent (``IF NOT EXISTS``). Domain tables and RLS policies land in S3.
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS pgcrypto")

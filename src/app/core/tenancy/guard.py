"""The fail-closed tenant guard.

Any tenant-scoped operation must go through :func:`require_tenant`, which raises
if no tenant is bound to the current context. Combined with database RLS
(TD-04 §4.0.1), this ensures a missing tenant context can never leak data — it
errors instead.
"""

from __future__ import annotations

from app.core.errors import TenantMissingError
from app.core.tenancy.context import get_tenant_id


def require_tenant() -> str:
    """Return the current tenant id or raise :class:`TenantMissingError`."""
    tenant_id = get_tenant_id()
    if not tenant_id:
        raise TenantMissingError("No tenant in context for a tenant-scoped operation.")
    return tenant_id

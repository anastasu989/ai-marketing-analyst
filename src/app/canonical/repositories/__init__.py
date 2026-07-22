"""Repository layer over the persisted domain model.

Re-exports use the explicit ``import X as X`` idiom so the names are treated as
re-exported by mypy under ``strict`` (``no_implicit_reexport``) unambiguously.
"""

from app.canonical.repositories.app_user import AppUserRepository as AppUserRepository
from app.canonical.repositories.base import (
    TenantScopedRepository as TenantScopedRepository,
)
from app.canonical.repositories.data_source import (
    DataSourceRepository as DataSourceRepository,
)
from app.canonical.repositories.link_token import (
    LinkTokenRepository as LinkTokenRepository,
    generate_link_token as generate_link_token,
)
from app.canonical.repositories.raw_object import (
    RawObjectRepository as RawObjectRepository,
)
from app.canonical.repositories.sync_run import SyncRunRepository as SyncRunRepository
from app.canonical.repositories.tenant import TenantRepository as TenantRepository

__all__ = [
    "AppUserRepository",
    "DataSourceRepository",
    "LinkTokenRepository",
    "RawObjectRepository",
    "SyncRunRepository",
    "TenantRepository",
    "TenantScopedRepository",
    "generate_link_token",
]

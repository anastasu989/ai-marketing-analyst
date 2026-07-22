"""Persisted domain model. Importing this package registers all tables on
``Base.metadata`` (used by Alembic and the ORM).

Re-exports use the explicit ``import X as X`` idiom so the names are treated as
re-exported by mypy under ``strict`` (``no_implicit_reexport``) unambiguously.
"""

from app.canonical.models.app_user import AppUser as AppUser
from app.canonical.models.data_source import DataSource as DataSource
from app.canonical.models.link_token import LinkToken as LinkToken
from app.canonical.models.raw_object import RawObject as RawObject
from app.canonical.models.sync_run import SyncRun as SyncRun
from app.canonical.models.tenant import Tenant as Tenant

__all__ = ["AppUser", "DataSource", "LinkToken", "RawObject", "SyncRun", "Tenant"]
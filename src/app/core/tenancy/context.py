"""The current tenant id, propagated via a context variable.

Set per HTTP request (API) or per task (worker) so every downstream operation —
including DB sessions and RLS — knows which tenant it acts for.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar, Token

_tenant_id_var: ContextVar[str | None] = ContextVar("tenant_id", default=None)


def set_tenant_id(tenant_id: str | None) -> Token[str | None]:
    """Bind ``tenant_id`` to the current context; returns a reset token."""
    return _tenant_id_var.set(tenant_id)


def get_tenant_id() -> str | None:
    """Return the tenant id bound to the current context, if any."""
    return _tenant_id_var.get()


def reset_tenant_id(token: Token[str | None]) -> None:
    """Restore the previous context value using a token from :func:`set_tenant_id`."""
    _tenant_id_var.reset(token)


@contextmanager
def tenant_context(tenant_id: str) -> Iterator[None]:
    """Scope a block of code to ``tenant_id``, restoring the previous value after."""
    token = set_tenant_id(tenant_id)
    try:
        yield
    finally:
        reset_tenant_id(token)

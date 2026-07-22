"""FastAPI dependencies for the Admin API."""

from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import Header

from app.core.config import get_settings
from app.core.errors import DependencyUnavailableError, UnauthorizedError

_BEARER_PREFIX = "Bearer "


def require_admin(authorization: Annotated[str | None, Header()] = None) -> None:
    """Guard admin endpoints with a static bearer token (fail-closed).

    Full JWT-based auth is a later concern; this is the minimal control-plane
    gate for MVP. Comparison is constant-time.
    """
    token = get_settings().admin_api_token
    if not token:
        raise DependencyUnavailableError("admin API is not configured")
    if authorization is None or not authorization.startswith(_BEARER_PREFIX):
        raise UnauthorizedError("missing bearer token")
    presented = authorization[len(_BEARER_PREFIX) :]
    if not secrets.compare_digest(presented, token):
        raise UnauthorizedError("invalid admin token")

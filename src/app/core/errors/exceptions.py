"""Application error hierarchy.

Each error carries a stable machine-readable ``code`` and a default
``http_status`` so the API layer (S8+) can render the RFC 7807 error envelope
described in TD-05 consistently.
"""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base class for all expected application errors.

    ``code`` is a stable, machine-readable identifier (e.g. ``not_found``);
    ``http_status`` is the default HTTP status for the API layer.
    """

    code: str = "internal_error"
    http_status: int = 500

    def __init__(
        self, message: str | None = None, *, details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(message or self.code)
        self.message = message or self.code
        self.details = details or {}


class ValidationError(AppError):
    code = "validation_error"
    http_status = 422


class UnauthorizedError(AppError):
    """Missing or invalid credentials (e.g. Admin API bearer token)."""

    code = "unauthorized"
    http_status = 401


class ForbiddenError(AppError):
    """Authenticated but not allowed to perform the action."""

    code = "forbidden"
    http_status = 403


class NotFoundError(AppError):
    code = "not_found"
    http_status = 404


class ConflictError(AppError):
    code = "conflict"
    http_status = 409


class TenantMissingError(AppError):
    """Raised when a tenant-scoped operation runs without a tenant in context.

    This is the fail-closed guard for multi-tenancy (see core/tenancy).
    """

    code = "tenant_missing"
    http_status = 403


class DependencyUnavailableError(AppError):
    """A required dependency (DB, Redis, external API) is unavailable."""

    code = "dependency_unavailable"
    http_status = 503


class SecretNotFoundError(AppError):
    code = "secret_not_found"
    http_status = 500

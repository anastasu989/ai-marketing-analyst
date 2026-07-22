"""Domain exception hierarchy shared across the application."""

from app.core.errors.exceptions import (
    AppError,
    ConflictError,
    DependencyUnavailableError,
    ForbiddenError,
    NotFoundError,
    SecretNotFoundError,
    TenantMissingError,
    UnauthorizedError,
    ValidationError,
)

__all__ = [
    "AppError",
    "ConflictError",
    "DependencyUnavailableError",
    "ForbiddenError",
    "NotFoundError",
    "SecretNotFoundError",
    "TenantMissingError",
    "UnauthorizedError",
    "ValidationError",
]

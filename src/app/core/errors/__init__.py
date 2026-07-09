"""Domain exception hierarchy shared across the application."""

from app.core.errors.exceptions import (
    AppError,
    ConflictError,
    DependencyUnavailableError,
    NotFoundError,
    SecretNotFoundError,
    TenantMissingError,
    ValidationError,
)

__all__ = [
    "AppError",
    "ConflictError",
    "DependencyUnavailableError",
    "NotFoundError",
    "SecretNotFoundError",
    "TenantMissingError",
    "ValidationError",
]

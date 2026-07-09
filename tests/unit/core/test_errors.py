from __future__ import annotations

from app.core.errors import (
    AppError,
    ConflictError,
    DependencyUnavailableError,
    NotFoundError,
    TenantMissingError,
    ValidationError,
)


def test_codes_and_status() -> None:
    assert (ValidationError().code, ValidationError().http_status) == ("validation_error", 422)
    assert (NotFoundError().code, NotFoundError().http_status) == ("not_found", 404)
    assert (ConflictError().code, ConflictError().http_status) == ("conflict", 409)
    assert (TenantMissingError().code, TenantMissingError().http_status) == ("tenant_missing", 403)
    assert DependencyUnavailableError().http_status == 503


def test_message_and_details() -> None:
    err = NotFoundError("nope", details={"id": "7"})
    assert err.message == "nope"
    assert err.details == {"id": "7"}
    assert isinstance(err, AppError)

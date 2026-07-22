"""API process entrypoint (FastAPI).

Assigns a ``trace_id`` per request and exposes liveness/readiness probes.
``/readyz`` checks DB and Redis connectivity (S2); it returns 503 if any
dependency is unavailable.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app import __version__
from app.api.routers.tenants import router as tenants_router
from app.api.routers.users import router as users_router
from app.core.cache import ping as redis_ping
from app.core.config import get_settings
from app.core.config.constants import REQUEST_ID_HEADER
from app.core.db import get_engine
from app.core.errors import AppError
from app.core.observability import (
    configure_logging,
    get_logger,
    get_trace_id,
    new_trace_id,
    set_trace_id,
)

logger = get_logger("app.api")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(
        level=settings.log_level,
        service_name=settings.service_name,
        console=settings.log_console,
    )
    logger.info("api.startup", extra={"env": settings.app_env, "version": __version__})
    yield
    logger.info("api.shutdown")


app = FastAPI(title="AI Marketing Analyst", version=__version__, lifespan=lifespan)

app.include_router(tenants_router)
app.include_router(users_router)


@app.exception_handler(AppError)
async def _app_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Render AppError as the RFC 7807-style envelope from TD-05 §5.1.2."""
    if not isinstance(exc, AppError):  # pragma: no cover - registered for AppError
        raise exc
    return JSONResponse(
        status_code=exc.http_status,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
                "trace_id": get_trace_id(),
            }
        },
    )


@app.middleware("http")
async def trace_id_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Bind a trace id (from the request header or freshly generated) for the request."""
    trace_id = request.headers.get(REQUEST_ID_HEADER) or new_trace_id()
    set_trace_id(trace_id)
    try:
        response = await call_next(request)
    finally:
        set_trace_id(None)
    response.headers[REQUEST_ID_HEADER] = trace_id
    return response


@app.get("/healthz", tags=["health"])
async def healthz() -> dict[str, str]:
    """Liveness probe. Does not check dependencies."""
    return {"status": "ok"}


def _check_db() -> bool:
    """Return True if the database answers a trivial query."""
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


@app.get("/readyz", tags=["health"])
def readyz() -> Response:
    """Readiness probe: checks DB and Redis connectivity.

    Sync ``def`` so FastAPI runs it in a threadpool (the checks are blocking).
    Returns 503 if any dependency is unavailable.
    """
    checks = {"db": _check_db(), "redis": redis_ping()}
    ready = all(checks.values())
    return JSONResponse(
        status_code=200 if ready else 503,
        content={"status": "ready" if ready else "not_ready", "checks": checks},
    )

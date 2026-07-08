"""API process entrypoint (FastAPI).

S1 scope: the app starts, assigns a ``trace_id`` per request, and exposes
liveness/readiness probes. Dependency checks in ``/readyz`` are stubbed until
S2 (DB/Redis are wired there).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request, Response

from app import __version__
from app.core.config import get_settings
from app.core.config.constants import REQUEST_ID_HEADER
from app.core.observability import (
    configure_logging,
    get_logger,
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


@app.get("/readyz", tags=["health"])
async def readyz() -> dict[str, object]:
    """Readiness probe.

    S1 stub: always ready. From S2 this checks DB and Redis connectivity.
    """
    return {"status": "ready", "checks": {}}

"""Structured logging with a cross-cutting ``trace_id``.

Implemented on the standard library only (no external logging dependency) so the
core stays lightweight and testable. Every log record carries the current
``trace_id`` taken from a :class:`contextvars.ContextVar`, which is set per HTTP
request (API) or per task (worker) in later stages.
"""

from __future__ import annotations

import json
import logging
import sys
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

# The active trace id for the current execution context (request/task).
_trace_id_var: ContextVar[str | None] = ContextVar("trace_id", default=None)

# Standard LogRecord attributes we do not want to duplicate into "extra".
_RESERVED_LOG_ATTRS = frozenset(
    logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys()
) | {"message", "asctime", "taskName"}


def new_trace_id() -> str:
    """Generate a fresh trace id."""
    return uuid.uuid4().hex


def set_trace_id(trace_id: str | None) -> None:
    """Bind ``trace_id`` to the current context."""
    _trace_id_var.set(trace_id)


def get_trace_id() -> str | None:
    """Return the trace id bound to the current context, if any."""
    return _trace_id_var.get()


class JsonFormatter(logging.Formatter):
    """Render log records as single-line JSON with the current trace id."""

    def __init__(self, service_name: str) -> None:
        super().__init__()
        self._service_name = service_name

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "service": self._service_name,
            "message": record.getMessage(),
            "trace_id": get_trace_id(),
        }
        # Merge structured extras passed via logger.info(..., extra={...}).
        for key, value in record.__dict__.items():
            if key not in _RESERVED_LOG_ATTRS and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


class ConsoleFormatter(logging.Formatter):
    """Human-friendly formatter for local development."""

    def format(self, record: logging.LogRecord) -> str:
        trace = get_trace_id()
        trace_part = f" [{trace[:8]}]" if trace else ""
        base = f"{record.levelname:<7}{trace_part} {record.name}: {record.getMessage()}"
        if record.exc_info:
            base = f"{base}\n{self.formatException(record.exc_info)}"
        return base


def configure_logging(
    *,
    level: str = "INFO",
    service_name: str = "ai-marketing-analyst",
    console: bool = False,
) -> None:
    """Configure the root logger. Idempotent: replaces existing handlers."""
    handler = logging.StreamHandler(stream=sys.stdout)
    formatter: logging.Formatter = (
        ConsoleFormatter() if console else JsonFormatter(service_name)
    )
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())


def get_logger(name: str) -> logging.Logger:
    """Return a named logger (thin wrapper for a single import point)."""
    return logging.getLogger(name)

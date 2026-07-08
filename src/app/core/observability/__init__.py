"""Observability primitives: structured logging with a cross-cutting trace_id.

Metrics and tracing are stubbed in S1 and fleshed out in later stages.
"""

from app.core.observability.logging import (
    configure_logging,
    get_logger,
    get_trace_id,
    new_trace_id,
    set_trace_id,
)

__all__ = [
    "configure_logging",
    "get_logger",
    "get_trace_id",
    "new_trace_id",
    "set_trace_id",
]

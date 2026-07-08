"""Immutable constants shared across the application.

Kept intentionally small in S1. Queue names, limits and timeouts are added in
later stages (S2+).
"""

from __future__ import annotations

# Header used to correlate a request/task across all components and logs.
REQUEST_ID_HEADER = "X-Request-ID"

# Process types dispatched from the single image (see docker/entrypoint.sh).
PROCESS_TYPES = ("api", "worker", "scheduler", "telegram")

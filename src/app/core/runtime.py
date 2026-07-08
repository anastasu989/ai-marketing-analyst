"""Shared runtime helpers for the long-running background processes.

S1 scope: a minimal, dependency-free supervised idle loop so that the
``worker``/``scheduler``/``telegram`` processes start, log, stay up, and shut
down gracefully. Real consumers/schedulers/pollers replace the loop body in
later stages.
"""

from __future__ import annotations

import signal
import threading

from app.core.config import get_settings
from app.core.observability import configure_logging, get_logger


def run_idle_process(name: str) -> None:
    """Start a named background process that idles until asked to stop.

    Handles SIGTERM/SIGINT for graceful shutdown (containers send SIGTERM).
    """
    settings = get_settings()
    configure_logging(
        level=settings.log_level,
        service_name=settings.service_name,
        console=settings.log_console,
    )
    logger = get_logger(f"app.{name}")
    stop_event = threading.Event()

    def _handle_signal(signum: int, _frame: object) -> None:
        logger.info(f"{name}.signal", extra={"signal": signal.Signals(signum).name})
        stop_event.set()

    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    logger.info(f"{name}.startup", extra={"env": settings.app_env})
    # Idle loop — replaced by real work (queue consumption, scheduling, polling)
    # in later stages. Wakes periodically so shutdown is responsive.
    while not stop_event.wait(timeout=5.0):
        pass
    logger.info(f"{name}.shutdown")

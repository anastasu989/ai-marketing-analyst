"""Worker process entrypoint (queue consumer).

S2: consumes the configured queues via the Redis broker, with graceful
shutdown and reconnect-on-failure. Real task handlers are registered from S4+.
"""

from __future__ import annotations

import signal
import threading

from app.core.config import get_settings
from app.core.observability import configure_logging, get_logger
from app.core.queue import get_broker
from app.core.queue.redis_broker import RedisBroker
from app.core.queue.worker import run_worker

logger = get_logger("app.worker")


def main() -> None:
    settings = get_settings()
    configure_logging(
        level=settings.log_level,
        service_name=settings.service_name,
        console=settings.log_console,
    )
    stop = threading.Event()

    def _handle_signal(signum: int, _frame: object) -> None:
        logger.info("worker.signal", extra={"signal": signal.Signals(signum).name})
        stop.set()

    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    logger.info("worker.startup", extra={"env": settings.app_env})
    while not stop.is_set():
        try:
            broker = get_broker()
            assert isinstance(broker, RedisBroker)
            run_worker(broker, stop=stop)
        except Exception:
            # e.g. Redis temporarily unavailable — back off and retry.
            logger.exception("worker.retry")
            stop.wait(timeout=5.0)
    logger.info("worker.shutdown")


if __name__ == "__main__":
    main()

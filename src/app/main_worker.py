"""Worker process entrypoint (queue consumer).

S1 scope: starts and idles. Queue consumption is implemented from S2/S4.
"""

from __future__ import annotations

from app.core.runtime import run_idle_process


def main() -> None:
    run_idle_process("worker")


if __name__ == "__main__":
    main()

"""Scheduler process entrypoint (beat).

S1 scope: starts and idles. Leader election and periodic scheduling land in S17.
"""

from __future__ import annotations

from app.core.runtime import run_idle_process


def main() -> None:
    run_idle_process("scheduler")


if __name__ == "__main__":
    main()

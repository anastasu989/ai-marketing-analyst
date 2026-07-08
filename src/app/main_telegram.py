"""Telegram process entrypoint (bot update intake).

S1 scope: starts and idles. Long polling / update handling lands in S18.
"""

from __future__ import annotations

from app.core.runtime import run_idle_process


def main() -> None:
    run_idle_process("telegram")


if __name__ == "__main__":
    main()

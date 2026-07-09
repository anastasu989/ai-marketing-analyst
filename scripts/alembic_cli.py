"""Cross-platform runner for Alembic.

Runs Alembic via ``python`` so it behaves identically on Windows and Linux
without relying on the console-scripts directory (``Scripts`` / ``bin``) being on
``PATH`` — the same issue the ``lint-imports`` console script has on Windows.

Usage::

    python scripts/alembic_cli.py upgrade head
    python scripts/alembic_cli.py downgrade -1
    python scripts/alembic_cli.py revision --autogenerate -m "add tenant table"

Config (``alembic.ini``) is read from the current directory, so run from the
repo root. ``alembic.ini`` already puts ``src`` on the path (``prepend_sys_path``);
we also insert it here defensively so ``app`` imports regardless of how deps
were installed.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))


def main() -> None:
    try:
        from alembic.config import main as alembic_main
    except Exception as exc:
        sys.stderr.write(
            "Alembic is not installed. Install dev dependencies first:  "
            'pip install -e ".[dev]"\n'
        )
        raise SystemExit(2) from exc
    alembic_main(argv=sys.argv[1:], prog="alembic")


if __name__ == "__main__":
    main()

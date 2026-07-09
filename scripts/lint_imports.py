"""Cross-platform runner for import-linter.

Runs exactly the same check as the ``lint-imports`` console script, but invoked
via ``python`` so it behaves identically on Windows and Linux without relying on
the console-scripts directory (``Scripts`` / ``bin``) being on ``PATH``.

Usage::

    python scripts/lint_imports.py [import-linter args...]

Notes:
- ``python -m importlinter`` does NOT work: the package has no ``__main__``.
- This resolves the ``lint-imports`` entry point registered by import-linter,
  so it is version-robust and equivalent to the console script.
"""

from __future__ import annotations

import sys
from importlib.metadata import entry_points
from pathlib import Path

# Ensure the `app` package is importable (import-linter imports the root package
# directly). This makes the check work from the repo root even without an
# editable install and regardless of how dev deps were installed.
_SRC = Path(__file__).resolve().parent.parent / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))


def _load_lint_imports():  # type: ignore[no-untyped-def]
    """Return the import-linter CLI callable, or exit with guidance if missing."""
    try:
        selected = entry_points().select(group="console_scripts", name="lint-imports")
    except Exception:
        selected = []
    for entry_point in selected:
        return entry_point.load()

    # Fallback to the known module path used by import-linter.
    try:
        from importlinter.cli import lint_imports

        return lint_imports
    except Exception as exc:
        sys.stderr.write(
            "import-linter is not installed (or its entry point was not found).\n"
            'Install dev dependencies first:  pip install -e ".[dev]"\n'
        )
        raise SystemExit(2) from exc


def main() -> None:
    command = _load_lint_imports()
    # The import-linter CLI is a Click command: calling it parses sys.argv and
    # exits with 0 (contracts kept) or 1 (violations), which propagates to the
    # shell / CI as the process exit code.
    command()


if __name__ == "__main__":
    main()

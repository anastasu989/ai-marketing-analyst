"""Registry mapping a data-source type to a connector factory.

Real connectors register here in S5+. In S4 it is an empty skeleton; the demo
connector is used directly in tests, and the ingestion task looks up by type
(raising for not-yet-implemented types).
"""

from __future__ import annotations

from collections.abc import Callable

from app.connectors.base.connector import Connector

_FACTORIES: dict[str, Callable[[], Connector]] = {}


def register(source_type: str, factory: Callable[[], Connector]) -> None:
    _FACTORIES[source_type] = factory


def get_connector(source_type: str) -> Connector:
    try:
        return _FACTORIES[source_type]()
    except KeyError as exc:
        raise KeyError(f"no connector registered for source type '{source_type}'") from exc


def registered_types() -> list[str]:
    return sorted(_FACTORIES)

"""A fixture-driven demo connector — the mock harness and the S4 DoD driver."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from app.connectors.base.connector import Connector
from app.connectors.base.types import FetchContext, RawRecord


class DemoConnector(Connector):
    """Yields the raw records it was constructed with; trivial normalize/load."""

    source_type = "demo"

    def __init__(self, records: list[RawRecord]) -> None:
        self._records = records

    def fetch(self, ctx: FetchContext) -> Iterator[RawRecord]:
        yield from self._records

    def normalize(self, record: RawRecord) -> Iterator[dict[str, object]]:
        yield {"size_bytes": len(record.content), "external_id": record.external_id}

    def load(self, records: Iterable[dict[str, object]], ctx: FetchContext) -> None:
        # Real persistence into canonical facts lands in later stages.
        return None

    def next_cursor(self, ctx: FetchContext) -> dict[str, object] | None:
        return {"count": len(self._records)}

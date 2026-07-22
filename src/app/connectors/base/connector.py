"""The connector contract: fetch -> normalize -> load."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator

from app.connectors.base.types import FetchContext, RawRecord


class Connector(ABC):
    """A source connector.

    Concrete connectors (Google Ads / GA4 / Tilda) arrive in S5–S7. The runner
    orchestrates the three phases and handles landing, journaling and cursors.
    """

    source_type: str

    @abstractmethod
    def fetch(self, ctx: FetchContext) -> Iterator[RawRecord]:
        """Yield raw records from the source for the given context."""

    @abstractmethod
    def normalize(self, record: RawRecord) -> Iterator[dict[str, object]]:
        """Transform one raw record into canonical rows."""

    @abstractmethod
    def load(self, records: Iterable[dict[str, object]], ctx: FetchContext) -> None:
        """Persist normalized rows (real persistence lands in S5+)."""

    def next_cursor(self, ctx: FetchContext) -> dict[str, object] | None:
        """Return the cursor to persist after a successful sync (default: none)."""
        return None

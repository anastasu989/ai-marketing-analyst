from __future__ import annotations

import pytest

from app.core.cache import ping

fakeredis = pytest.importorskip("fakeredis")


def test_ping_true_on_live_client() -> None:
    client = fakeredis.FakeRedis(decode_responses=True)
    assert ping(client=client) is True


def test_ping_false_on_broken_client() -> None:
    class Broken:
        def ping(self) -> bool:
            raise ConnectionError("down")

    assert ping(client=Broken()) is False

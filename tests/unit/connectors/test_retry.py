"""Unit tests for retry_call (injected sleep — no real delays)."""

from __future__ import annotations

import pytest

from app.connectors.base import retry_call


def _noop_sleep(_delay: float) -> None:
    return None


def test_retry_succeeds_after_failures() -> None:
    calls = {"n": 0}

    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise ValueError("boom")
        return "ok"

    assert retry_call(flaky, attempts=3, sleep=_noop_sleep) == "ok"
    assert calls["n"] == 3


def test_retry_raises_after_exhausting_attempts() -> None:
    def always_fail() -> str:
        raise RuntimeError("nope")

    with pytest.raises(RuntimeError):
        retry_call(always_fail, attempts=2, sleep=_noop_sleep)


def test_retry_rejects_zero_attempts() -> None:
    with pytest.raises(ValueError, match="attempts"):
        retry_call(lambda: "x", attempts=0)

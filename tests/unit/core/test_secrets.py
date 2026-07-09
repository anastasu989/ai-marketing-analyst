from __future__ import annotations

import pytest

from app.core.errors import SecretNotFoundError
from app.core.secrets import EnvSecretsProvider


def test_resolves_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SECRET_TILDA_ACME", "s3cr3t")
    provider = EnvSecretsProvider()
    assert provider.get_secret("tilda/acme") == "s3cr3t"


def test_missing_raises() -> None:
    with pytest.raises(SecretNotFoundError):
        EnvSecretsProvider().get_secret("does/not-exist")

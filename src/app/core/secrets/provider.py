"""Secret access abstraction.

The rest of the system references secrets by an opaque ``ref`` (e.g. what is
stored in ``data_source.secret_ref``) and never handles raw values inline. In
S2 we ship the dev-oriented :class:`EnvSecretsProvider`; a real Secrets
Manager / KMS provider is added later behind the same interface.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Protocol, runtime_checkable

from app.core.errors import SecretNotFoundError


@runtime_checkable
class SecretsProvider(Protocol):
    """Resolves an opaque secret reference to its value."""

    def get_secret(self, ref: str) -> str: ...


class EnvSecretsProvider:
    """Development provider: resolves ``ref`` from environment variables.

    A reference ``"tilda/acme"`` maps to env var ``SECRET_TILDA_ACME``.
    """

    _PREFIX = "SECRET_"

    def _env_name(self, ref: str) -> str:
        normalized = ref.upper().replace("/", "_").replace("-", "_").replace(".", "_")
        return f"{self._PREFIX}{normalized}"

    def get_secret(self, ref: str) -> str:
        value = os.environ.get(self._env_name(ref))
        if value is None:
            raise SecretNotFoundError(
                f"Secret not found for ref '{ref}'.", details={"ref": ref}
            )
        return value


@lru_cache(maxsize=1)
def get_secrets_provider() -> SecretsProvider:
    """Return the process-wide secrets provider.

    S2: always the env provider. Later stages select a real provider by
    environment (dev vs staging/prod).
    """
    return EnvSecretsProvider()

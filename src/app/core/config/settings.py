"""Typed application settings, loaded from environment variables / .env.

S1 scope: only fields needed to start processes and configure logging are used.
Fields for Postgres/Redis/object storage are declared as placeholders for later
stages (S2+) and are intentionally not consumed yet.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration object. Instantiated once via ``get_settings()``."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Core / runtime -----------------------------------------------------
    app_env: Literal["dev", "staging", "prod"] = Field(default="dev")
    service_name: str = Field(default="ai-marketing-analyst")
    log_level: str = Field(default="INFO")
    # Emit human-readable logs instead of JSON (handy for local dev).
    log_console: bool = Field(default=False)

    # --- API ----------------------------------------------------------------
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    # Bearer token guarding the Admin API. When unset, the Admin API is closed.
    admin_api_token: str | None = Field(default=None)

    # --- Placeholders for later stages (declared, not used in S1) -----------
    database_url: str = Field(
        default="postgresql+psycopg://app:app@localhost:5432/app",
    )
    redis_url: str = Field(default="redis://localhost:6379/0")
    object_storage_endpoint: str = Field(default="http://localhost:9000")

    @property
    def is_dev(self) -> bool:
        return self.app_env == "dev"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings singleton."""
    return Settings()

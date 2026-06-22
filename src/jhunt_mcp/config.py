"""Environment-driven settings (read from `.env` / process env)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All runtime configuration. Secrets come from the env, never source."""

    model_config = SettingsConfigDict(
        env_prefix="JHUNT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    # Optional: enables geocoding + geo/map-region search. Uses the conventional
    # GOOGLE_MAPS_API_KEY name (no JHUNT_ prefix) via an explicit alias.
    google_maps_api_key: str | None = Field(
        default=None, validation_alias="GOOGLE_MAPS_API_KEY"
    )

    db_path: Path = Path("data/jhunt.db")

    user_agent: str = "j-hunt-mcp/0.1 (+https://github.com/KaungHtunThant/j-hunt-mcp)"
    request_timeout: float = 20.0
    rate_limit_per_host: float = 1.0  # min seconds between requests to the same host

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path}"


@lru_cache
def get_settings() -> Settings:
    return Settings()

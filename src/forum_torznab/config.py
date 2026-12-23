"""Settings, read from environment variables and an optional `.env` file."""

from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64; rv:130.0) Gecko/20100101 Firefox/130.0"


class Settings(BaseSettings):
    """Every field maps to the upper-case environment variable of the same name."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # `API_KEY=` means "not set"
        extra="ignore",
        frozen=True,
    )

    site_url: str  # required: there is no built-in site
    api_key: SecretStr | None = None
    max_topics: int = Field(15, ge=1, le=100)
    cache_ttl: int = Field(1800, ge=0)
    search_cache_ttl: int = Field(300, ge=0)
    request_timeout: float = Field(30.0, gt=0)
    concurrency: int = Field(8, ge=1, le=16)
    search_timeout: float = Field(20.0, gt=0)
    seeders: int = Field(1, ge=0)
    user_agent: str = DEFAULT_USER_AGENT
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("site_url")
    @classmethod
    def _normalise_url(cls, value: str) -> str:
        value = value.strip()
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            raise ValueError("must be a full http(s) URL, e.g. https://example.org/")
        return value.rstrip("/") + "/"

    @field_validator("log_level", mode="before")
    @classmethod
    def _upper_log_level(cls, value: str) -> str:
        return value.upper()

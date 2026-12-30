"""Settings that come from the environment, or from .env in the repo root."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    database_url: str
    database_url_unpooled: str | None = None
    app_passphrase_hash: str = ""
    # Encrypts the saved timetable link.
    feed_key: str = ""
    # Only turned off by `npm run dev`, which runs over plain http.
    secure_cookies: bool = True


@lru_cache
def get_config() -> Config:
    return Config()  # type: ignore[call-arg]  # values come from the environment

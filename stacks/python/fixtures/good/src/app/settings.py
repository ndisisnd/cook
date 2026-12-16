"""Settings read from the environment."""

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_")

    jwt_key: SecretStr
    jwt_audience: str = "app"
    jwt_issuer: str = "https://auth.example"
    allowed_origins: tuple[str, ...] = ()
    debug: bool = False
    max_body_size: int = 1_048_576
    claude_model: str = "claude-opus-5-5"
    claude_timeout: float = 60.0
    claude_max_retries: int = 2


@lru_cache
def get_settings() -> Settings:
    return Settings()

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    database_url: str = "postgresql+psycopg://user:password@localhost:5432/kochwiki"


@lru_cache
def get_database_settings() -> DatabaseSettings:
    return DatabaseSettings()

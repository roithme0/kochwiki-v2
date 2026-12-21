from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.urls import validate_http_origin

MIN_SEARCH_RESULTS = 1
MAX_SEARCH_RESULTS = 20
DEFAULT_SEARCH_RESULTS = 5

STORAGE_DIMENSIONS = 3072
PROFILE = "semantic-text-v1"


class EmbeddingSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    ai_service_gateway_url: str | None = None

    @field_validator("ai_service_gateway_url", mode="before")
    @classmethod
    def validate_ai_service_gateway_url(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return None
            validate_http_origin(value, allow_trailing_slash=True)
            return value.rstrip("/")
        return value


@lru_cache
def get_embedding_settings() -> EmbeddingSettings:
    return EmbeddingSettings()

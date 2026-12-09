from functools import lru_cache
from typing import Final

from pydantic import (
    Field,
    SecretStr,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.urls import validate_http_origin

MAX_OBJECT_KEY_UTF8_BYTES: Final = 1024


class StorageSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="STORAGE_",
        extra="ignore",
        hide_input_in_errors=True,
        frozen=True,
    )

    endpoint_url: str
    public_origin: str
    region: str = Field(min_length=1)
    bucket_recipe_images: str = Field(min_length=1)
    bucket_foodstuff_images: str = Field(min_length=1)
    access_key_id: SecretStr
    secret_access_key: SecretStr

    @model_validator(mode="after")
    def validate_distinct_buckets(self) -> "StorageSettings":
        if self.bucket_recipe_images == self.bucket_foodstuff_images:
            raise ValueError("Recipe and foodstuff image buckets must be distinct")
        return self

    @field_validator("endpoint_url", "public_origin")
    @classmethod
    def validate_origin(cls, value: str) -> str:
        validate_http_origin(value, allow_trailing_slash=True)
        return value.rstrip("/")

    @field_validator("access_key_id", "secret_access_key")
    @classmethod
    def validate_credential(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("Storage credentials must not be empty")
        return value


@lru_cache
def get_storage_settings() -> StorageSettings | None:
    try:
        return StorageSettings()
    except ValidationError as error:
        errors = error.errors(
            include_url=False, include_context=False, include_input=False
        )
        missing_fields = {item["loc"] for item in errors if item["type"] == "missing"}
        expected_fields = {(name,) for name in StorageSettings.model_fields}
        if len(errors) == len(expected_fields) and missing_fields == expected_fields:
            return None
        raise

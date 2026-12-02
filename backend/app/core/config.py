from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_version: str = "0.0.0"
    csrf_trusted_origins: str = ""
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    @field_validator("app_version")
    @classmethod
    def validate_app_version(cls, value: str) -> str:
        version = value.strip()
        if not version:
            raise ValueError("App version must not be empty")
        return version

    @field_validator("csrf_trusted_origins")
    @classmethod
    def validate_csrf_trusted_origins(cls, value: str) -> str:
        from app.core.urls import validate_http_origin

        for origin in value.split(","):
            if not origin.strip():
                continue
            validate_http_origin(origin.strip())
            if "*" in origin:
                raise ValueError("CSRF trusted origins must not contain wildcards")
        return value

    @property
    def csrf_trusted_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.csrf_trusted_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()

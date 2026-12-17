from datetime import timedelta
from functools import lru_cache
from urllib.parse import urlsplit

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.urls import validate_http_url

LOGIN_COOKIE = "kochwiki_login"
LOGIN_COOKIE_PATH = "/api/auth"
LOGIN_TRANSACTION_LIFETIME_SECONDS = 600

DISPLAY_NAME_MIN_LENGTH = 1
DISPLAY_NAME_MAX_LENGTH = 50
AGENT_NOTE_MAX_LENGTH = 2000
DELEGATION_TOKEN_HASH_LENGTH = 64

SESSION_COOKIE = "kochwiki_session"
SESSION_COOKIE_PATH = "/api"
SESSION_LIFETIME_SECONDS = 30 * 24 * 60 * 60
SESSION_LIFETIME = timedelta(seconds=SESSION_LIFETIME_SECONDS)


class OIDCSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    oidc_issuer: str | None = None
    oidc_client_id: str = "kochwiki"
    oidc_client_secret: SecretStr | None = None
    oidc_callback_url: str | None = None
    oidc_backchannel_url: str | None = None
    oidc_allow_insecure_http: bool = False

    @field_validator(
        "oidc_issuer",
        "oidc_client_secret",
        "oidc_callback_url",
        "oidc_backchannel_url",
        mode="before",
    )
    @classmethod
    def empty_oidc_value(cls, value: object) -> object:
        return None if value == "" else value

    @model_validator(mode="after")
    def validate_oidc(self) -> "OIDCSettings":
        values = (
            self.oidc_issuer,
            self.oidc_client_secret,
            self.oidc_callback_url,
        )
        if not any(values):
            if self.oidc_backchannel_url:
                raise ValueError("OIDC_BACKCHANNEL_URL requires OIDC configuration")
            return self
        if not all(values):
            raise ValueError(
                "Set OIDC_ISSUER, OIDC_CLIENT_SECRET and OIDC_CALLBACK_URL together"
            )
        assert self.oidc_issuer and self.oidc_callback_url and self.oidc_client_secret
        for value in (
            self.oidc_issuer,
            self.oidc_callback_url,
            self.oidc_backchannel_url,
        ):
            if value is None:
                continue
            url = validate_http_url(value)
            local_hosts = {"localhost", "127.0.0.1", "::1"}
            if value == self.oidc_backchannel_url:
                local_hosts.add("host.docker.internal")
            allowed_http = url.scheme == "http" and (
                url.hostname in local_hosts or self.oidc_allow_insecure_http
            )
            if url.scheme != "https" and not allowed_http:
                raise ValueError(
                    "OIDC URLs require HTTPS, except local development addresses"
                )
            if "?" in value or "#" in value or "*" in value:
                raise ValueError(
                    "OIDC URLs must not contain queries, fragments or wildcards"
                )
        if self.oidc_issuer.endswith("/") or (self.oidc_backchannel_url or "").endswith(
            "/"
        ):
            raise ValueError("OIDC issuer/backchannel URLs must not end with a slash")
        if urlsplit(self.oidc_callback_url).path != "/api/auth/callback":
            raise ValueError("OIDC_CALLBACK_URL must use /api/auth/callback")
        if not self.oidc_client_id.strip():
            raise ValueError("OIDC_CLIENT_ID must not be empty")
        secret = self.oidc_client_secret.get_secret_value()
        if (
            secret == "xxxx"
            or len(secret) < 32
            or any(char.isspace() for char in secret)
        ):
            raise ValueError(
                "OIDC_CLIENT_SECRET must be a configured secret of at least 32 characters"
            )

        return self


@lru_cache
def get_oidc_settings() -> OIDCSettings:
    return OIDCSettings()

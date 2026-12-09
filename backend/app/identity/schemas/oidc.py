import unicodedata
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.identity.config import DISPLAY_NAME_MAX_LENGTH, DISPLAY_NAME_MIN_LENGTH


class Discovery(BaseModel):
    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    jwks_uri: str
    end_session_endpoint: str


class TokenResponse(BaseModel):
    id_token: str


class Identity(BaseModel):
    model_config = ConfigDict(strict=True)

    iss: str
    sub: str = Field(min_length=1)
    email: str = Field(min_length=1)
    email_verified: bool
    display_name: str = Field(
        alias="displayName",
        min_length=DISPLAY_NAME_MIN_LENGTH,
        max_length=DISPLAY_NAME_MAX_LENGTH,
    )
    nonce: str

    @field_validator("display_name", mode="before")
    @classmethod
    def validate_display_name(cls, value: object) -> object:
        if isinstance(value, str) and any(
            unicodedata.category(char) == "Cc" for char in value
        ):
            raise ValueError("Invalid display name")
        return value


@dataclass(frozen=True)
class LoginStart:
    url: str
    browser_binding: str


@dataclass(frozen=True)
class CompletedLogin:
    identity: Identity
    id_token: str


class LogoutOut(BaseModel):
    redirect_url: str

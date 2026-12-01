from pathlib import Path
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.identity.config import OIDCSettings
from app.infrastructure.database.config import DatabaseSettings
from app.infrastructure.embeddings.config import EmbeddingSettings
from app.infrastructure.mcp.config import MCPSettings
from app.infrastructure.storage.config import StorageSettings, get_storage_settings


def test_storage_normalizes_trailing_slash() -> None:
    origin = "https://example.com/"
    storage = StorageSettings(
        endpoint_url=origin,
        public_origin=origin,
        region="garage",
        bucket_recipe_images="recipes",
        bucket_foodstuff_images="foodstuffs",
        access_key_id="test-key",
        secret_access_key="test-secret",
    )
    assert storage.endpoint_url == storage.public_origin == origin.rstrip("/")


def test_oidc_preserves_exact_issuer_spelling_and_its_path() -> None:
    issuer = "https://IDP.example:443/realms/services"
    settings = OIDCSettings(
        _env_file=None,
        oidc_issuer=issuer,
        oidc_client_secret="test-client-secret-value-at-least-32-characters",
        oidc_callback_url="https://wiki.example/api/auth/callback",
    )
    assert settings.oidc_issuer == issuer


@pytest.mark.parametrize("suffix", ["?", "#", "\n", "/"])
def test_oidc_keeps_stricter_issuer_policy(suffix: str) -> None:
    with pytest.raises(ValidationError):
        OIDCSettings(
            _env_file=None,
            oidc_issuer=f"https://idp.example/realms/services{suffix}",
            oidc_client_secret="test-client-secret-value-at-least-32-characters",
            oidc_callback_url="https://wiki.example/api/auth/callback",
        )


def test_infrastructure_environment_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://db.example/test")
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "localhost, example.com:*")
    monkeypatch.setenv("AI_GATEWAY_URL", " https://gateway.example/ ")
    assert (
        DatabaseSettings(_env_file=None).database_url == "postgresql://db.example/test"
    )
    assert MCPSettings(_env_file=None).allowed_host_list == [
        "localhost",
        "example.com:*",
    ]
    assert EmbeddingSettings(_env_file=None).ai_gateway_url == "https://gateway.example"


def test_independent_environment_loaders(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OIDC_ISSUER", "https://identity.example")
    monkeypatch.setenv("OIDC_CLIENT_SECRET", "a" * 32)
    monkeypatch.setenv("OIDC_CALLBACK_URL", "https://app.example/api/auth/callback")
    monkeypatch.setenv("STORAGE_ENDPOINT_URL", "https://storage.example")
    monkeypatch.setenv("STORAGE_PUBLIC_ORIGIN", "https://public.example")
    monkeypatch.setenv("STORAGE_REGION", "region")
    monkeypatch.setenv("STORAGE_BUCKET_RECIPE_IMAGES", "recipes")
    monkeypatch.setenv("STORAGE_BUCKET_FOODSTUFF_IMAGES", "foodstuffs")
    monkeypatch.setenv("STORAGE_ACCESS_KEY_ID", "access")
    monkeypatch.setenv("STORAGE_SECRET_ACCESS_KEY", "secret")
    assert OIDCSettings(_env_file=None).oidc_issuer == "https://identity.example"
    storage = StorageSettings(_env_file=None)
    assert storage.bucket_recipe_images == "recipes"
    assert "oidc_issuer" not in Settings.model_fields
    assert "storage_region" not in Settings.model_fields


def test_unconfigured_storage_is_unavailable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    with patch.dict("os.environ", {}, clear=True):
        get_storage_settings.cache_clear()
        try:
            assert get_storage_settings() is None
        finally:
            get_storage_settings.cache_clear()


def test_storage_settings_load_dotenv_and_are_cache_keys(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / ".env").write_text(
        "STORAGE_ENDPOINT_URL=https://storage.example\n"
        "STORAGE_PUBLIC_ORIGIN=https://public.example\n"
        "STORAGE_REGION=region\n"
        "STORAGE_BUCKET_RECIPE_IMAGES=recipes\n"
        "STORAGE_BUCKET_FOODSTUFF_IMAGES=foodstuffs\n"
        "STORAGE_ACCESS_KEY_ID=access\n"
        "STORAGE_SECRET_ACCESS_KEY=secret\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    with patch.dict("os.environ", {}, clear=True):
        get_storage_settings.cache_clear()
        try:
            settings = get_storage_settings()
            assert settings is not None
            assert settings.endpoint_url == "https://storage.example"
            assert get_storage_settings() is settings
            assert {settings: "cached"}[settings] == "cached"
        finally:
            get_storage_settings.cache_clear()


@pytest.mark.parametrize("name", ["OIDC_ISSUER", "STORAGE_ENDPOINT_URL"])
def test_application_creation_rejects_partial_subsystem_configuration(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    from app import main
    from app.identity.config import get_oidc_settings
    from app.infrastructure.storage.config import get_storage_settings

    monkeypatch.setenv(name, "https://example.invalid")
    get_oidc_settings.cache_clear()
    get_storage_settings.cache_clear()
    try:
        with pytest.raises(ValidationError):
            main.create_app()
    finally:
        get_oidc_settings.cache_clear()
        get_storage_settings.cache_clear()

from pathlib import Path
from unittest.mock import patch

import pytest

from app.infrastructure.storage.config import StorageSettings, get_storage_settings


def test_storage_loads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STORAGE_ENDPOINT_URL", "https://storage.example")
    monkeypatch.setenv("STORAGE_PUBLIC_ORIGIN", "https://public.example")
    monkeypatch.setenv("STORAGE_REGION", "region")
    monkeypatch.setenv("STORAGE_BUCKET_RECIPE_IMAGES", "recipes")
    monkeypatch.setenv("STORAGE_BUCKET_FOODSTUFF_IMAGES", "foodstuffs")
    monkeypatch.setenv("STORAGE_ACCESS_KEY_ID", "access")
    monkeypatch.setenv("STORAGE_SECRET_ACCESS_KEY", "secret")
    assert StorageSettings(_env_file=None).bucket_recipe_images == "recipes"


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

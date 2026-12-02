import pytest
from pydantic import ValidationError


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

import pytest
from pydantic import ValidationError

from app.identity.config import OIDCSettings


def test_oidc_loads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OIDC_ISSUER", "https://identity.example")
    monkeypatch.setenv("OIDC_CLIENT_SECRET", "a" * 32)
    monkeypatch.setenv("OIDC_CALLBACK_URL", "https://app.example/api/auth/callback")
    assert OIDCSettings(_env_file=None).oidc_issuer == "https://identity.example"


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

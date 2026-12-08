from collections.abc import Callable

import pytest
from pydantic import ValidationError

from app.identity.schemas.oidc import Identity
from app.identity.schemas.user import UserOut


def test_display_name_limit_on_identity_and_storage(
    provider_user: Callable[[str], UserOut],
) -> None:
    assert provider_user("x" * 50).display_name == "x" * 50
    with pytest.raises(ValidationError):
        provider_user("x" * 51)


@pytest.mark.parametrize("display_name", ["  Name  ", "   ", "\u2003Name\u00a0"])
def test_provider_display_name_is_preserved_in_storage(
    provider_user: Callable[[str], UserOut], display_name: str
) -> None:
    assert provider_user(display_name).display_name == display_name


@pytest.mark.parametrize("display_name", ["", "Name\n"])
def test_identity_rejects_empty_or_control_character_display_name(
    display_name: str,
) -> None:
    with pytest.raises(ValidationError):
        Identity(
            iss="https://example.invalid",
            sub="subject",
            email="user@example.invalid",
            email_verified=False,
            displayName=display_name,
            nonce="nonce",
        )

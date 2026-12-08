from collections.abc import Callable

import pytest
from pydantic import ValidationError

from app.identity.schemas.user import UserOut


def test_display_name_limit_on_identity_and_storage(
    provider_user: Callable[[str], UserOut],
) -> None:
    assert provider_user("x" * 50).display_name == "x" * 50
    with pytest.raises(ValidationError):
        provider_user("x" * 51)

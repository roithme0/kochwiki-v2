from collections.abc import Callable
from urllib.parse import quote

import pytest

from app.identity.schemas.user import UserOut


@pytest.fixture
def mcp_user(provider_user: Callable[[str], UserOut]) -> UserOut:
    return provider_user("MCP caller")


@pytest.fixture
def mcp_headers(mcp_user: UserOut) -> dict[str, str]:
    return {
        "X-Application-User": f"{quote(mcp_user.issuer, safe="")}:{quote(mcp_user.subject, safe="")}"
    }

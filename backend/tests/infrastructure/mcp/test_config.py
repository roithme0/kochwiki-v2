import pytest

from app.infrastructure.mcp.config import MCPSettings


def test_mcp_loads_allowed_hosts_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "localhost, example.com:*")
    assert MCPSettings(_env_file=None).allowed_host_list == [
        "localhost",
        "example.com:*",
    ]

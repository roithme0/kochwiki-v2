from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class MCPSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    mcp_allowed_hosts: str = (
        "localhost,localhost:*,127.0.0.1,127.0.0.1:*,[::1],[::1]:*,backend,backend:*"
    )

    @property
    def allowed_host_list(self) -> list[str]:
        return [
            host.strip() for host in self.mcp_allowed_hosts.split(",") if host.strip()
        ]


@lru_cache
def get_mcp_settings() -> MCPSettings:
    return MCPSettings()

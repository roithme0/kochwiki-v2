import pytest

from app.infrastructure.database.config import DatabaseSettings


def test_database_loads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://db.example/test")
    assert (
        DatabaseSettings(_env_file=None).database_url == "postgresql://db.example/test"
    )

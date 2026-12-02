from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.identity.dependencies import require_current_user
from app.identity.models.user import User
from app.infrastructure.database.session import get_db, get_write_db
from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    with TestClient(
        create_app(), headers={"Origin": "http://localhost:8000"}
    ) as test_client:
        yield test_client


@pytest.fixture
def route_dependencies(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[User, Session]]:
    user = User(id=42)
    session = Session()
    monkeypatch.setitem(client.app.dependency_overrides, get_db, lambda: session)
    monkeypatch.setitem(client.app.dependency_overrides, get_write_db, lambda: session)
    monkeypatch.setitem(
        client.app.dependency_overrides, require_current_user, lambda: user
    )
    try:
        yield user, session
    finally:
        session.close()

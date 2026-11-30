import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    with TestClient(
        create_app(), headers={"Origin": "http://localhost:8000"}
    ) as test_client:
        yield test_client

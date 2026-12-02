from http import HTTPStatus

from fastapi.testclient import TestClient


def test_root_returns_greeting(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {"message": "Hello World"}

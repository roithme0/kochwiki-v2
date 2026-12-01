from http import HTTPStatus
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient


def test_version_endpoint_returns_configured_version_as_plain_text(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    expected_version = "1.2.3"

    def settings() -> SimpleNamespace:
        return SimpleNamespace(app_version=expected_version)

    monkeypatch.setattr("app.api.meta.get_settings", settings)

    response = client.get("/meta/version")

    assert response.status_code == HTTPStatus.OK
    assert response.text == expected_version
    assert response.headers["content-type"].startswith("text/plain")


def test_version_response_is_declared_as_plain_text(client: TestClient) -> None:
    schema = client.get("/api/openapi.json").json()

    response_content = schema["paths"]["/meta/version"]["get"]["responses"]["200"][
        "content"
    ]

    assert response_content == {"text/plain": {"schema": {"type": "string"}}}

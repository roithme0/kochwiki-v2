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

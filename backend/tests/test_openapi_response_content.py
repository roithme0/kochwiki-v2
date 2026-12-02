from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    ("path", "method", "status", "expected_content"),
    [
        pytest.param(
            "/meta/version",
            "get",
            HTTPStatus.OK,
            {"text/plain": {"schema": {"type": "string"}}},
            id="version-plain-text",
        ),
    ],
)
def test_openapi_declares_response_content(
    client: TestClient,
    path: str,
    method: str,
    status: HTTPStatus,
    expected_content: dict[str, object],
) -> None:
    response = client.get("/api/openapi.json")
    assert response.status_code == HTTPStatus.OK

    content = response.json()["paths"][path][method]["responses"][str(status)][
        "content"
    ]
    assert content == expected_content

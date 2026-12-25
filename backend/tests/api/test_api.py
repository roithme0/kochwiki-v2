from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient


def test_openapi_declares_validation_error_contract(client: TestClient) -> None:
    openapi = client.get("/api/openapi.json").json()
    schemas = openapi["components"]["schemas"]
    assert set(schemas["HTTPValidationError"]["properties"]) == {"detail"}
    assert set(schemas["ValidationError"]["properties"]) == {
        "loc",
        "msg",
        "type",
        "input",
        "ctx",
    }
    assert "RequestValidationErrorResponse" not in schemas

    validation_schema = {"$ref": "#/components/schemas/HTTPValidationError"}
    for path in ("/foodstuffs", "/recipes", "/recipe-presentations/resolve"):
        response = openapi["paths"][path]["post"]["responses"]["422"]
        assert response["content"]["application/json"]["schema"] == validation_schema


def test_missing_route_error_response(client: TestClient) -> None:
    assert client.get("/missing-route").json() == {"detail": "Not Found"}


def test_openapi_declares_error_response_schema(client: TestClient) -> None:
    schemas = client.get("/api/openapi.json").json()["components"]["schemas"]
    assert schemas["ErrorResponse"]["properties"] == {
        "detail": {"type": "string", "title": "Detail"}
    }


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

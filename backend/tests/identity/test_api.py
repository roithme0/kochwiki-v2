from collections.abc import Callable
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.identity.schemas.user import UserOut


def test_current_user_success_response_follows_closed_schema(
    client: TestClient,
    sign_in: Callable[[TestClient], UserOut],
) -> None:
    schema = client.get("/api/openapi.json").json()["components"]["schemas"]["UserOut"]
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(schema["properties"])

    user = sign_in(client)
    response = client.get("/auth/me")
    assert response.status_code == HTTPStatus.OK
    assert response.json() == user.model_dump()
    assert set(response.json()) == set(schema["properties"])
    UserOut.model_validate(response.json())

    with pytest.raises(ValidationError) as error:
        UserOut.model_validate({**user.model_dump(), "unexpected": True})
    assert error.value.errors()[0]["type"] == "extra_forbidden"

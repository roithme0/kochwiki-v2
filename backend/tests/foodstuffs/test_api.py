from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.schemas.errors import ErrorResponse
from app.foodstuffs.schemas.foodstuff import FoodstuffOut
from tests.foodstuffs.helpers import create_foodstuff
from tests.recipes.helpers import create_recipe, recipe_version_payload


@pytest.mark.usefixtures("signed_in_user")
def test_foodstuff_lists_all_referencing_recipe_versions(client: TestClient) -> None:
    foodstuff = create_foodstuff(client)
    initial_recipe_version = create_recipe(client, "Initial", foodstuff["id"])
    draft_recipe_version = client.post(
        f"/recipes/{initial_recipe_version['recipeLineageId']}/drafts",
        json=recipe_version_payload("Draft", foodstuff["id"]),
    ).json()
    active_recipe_version = client.post(
        f"/recipes/{initial_recipe_version['recipeLineageId']}/publish",
        json=recipe_version_payload("Published", foodstuff["id"]),
    ).json()

    response = client.get(f"/foodstuffs/{foodstuff['id']}")

    assert response.status_code == HTTPStatus.OK
    assert response.json()["recipeVersionIds"] == sorted(
        [
            initial_recipe_version["recipeVersionId"],
            draft_recipe_version["recipeVersionId"],
            active_recipe_version["recipeVersionId"],
        ]
    )


@pytest.mark.usefixtures("signed_in_user")
def test_foodstuff_success_responses_follow_closed_schema(client: TestClient) -> None:
    schema = client.get("/api/openapi.json").json()["components"]["schemas"][
        "FoodstuffOut"
    ]
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(schema["properties"])

    created = create_foodstuff(client, kcal=370.5, protein=None)
    foodstuff_id = created["id"]
    patched = client.patch(f"/foodstuffs/{foodstuff_id}", json={"brand": "Updated"})
    assert patched.status_code == HTTPStatus.OK
    for body in (
        created,
        client.get("/foodstuffs").json()[0],
        patched.json(),
    ):
        assert set(body) == set(schema["properties"])
        assert body["kcal"] == 370.5
        assert body["protein"] is None
        FoodstuffOut.model_validate(body)

    detail = client.get(f"/foodstuffs/{foodstuff_id}").json()
    detail_schema = client.get("/api/openapi.json").json()["components"]["schemas"][
        "FoodstuffDetailOut"
    ]
    assert detail_schema["additionalProperties"] is False
    assert set(detail_schema["required"]) == set(detail_schema["properties"])
    assert set(detail) == set(detail_schema["properties"])
    assert detail == {**patched.json(), "isOwner": True}

    with pytest.raises(ValidationError) as error:
        FoodstuffOut.model_validate({**created, "unexpected": True})
    assert error.value.errors()[0]["type"] == "extra_forbidden"


@pytest.mark.usefixtures("signed_in_user")
def test_foodstuff_deletion_is_blocked_by_historical_or_draft_only_references(
    client: TestClient,
) -> None:
    historical_foodstuff = create_foodstuff(client, name="Historical")
    replacement_foodstuff = create_foodstuff(client, name="Replacement")
    historical_recipe_version = create_recipe(
        client, "Historical reference", historical_foodstuff["id"]
    )
    assert (
        client.post(
            f"/recipes/{historical_recipe_version['recipeLineageId']}/publish",
            json=recipe_version_payload(
                "Replacement reference", replacement_foodstuff["id"]
            ),
        ).status_code
        == HTTPStatus.OK
    )
    assert (
        client.delete(f"/foodstuffs/{historical_foodstuff['id']}").status_code
        == HTTPStatus.CONFLICT
    )

    draft_foodstuff = create_foodstuff(client, name="Draft only")
    draft_recipe_version = create_recipe(client, "Draft reference")
    draft_version = client.post(
        f"/recipes/{draft_recipe_version['recipeLineageId']}/drafts",
        json=recipe_version_payload("Draft reference", draft_foodstuff["id"]),
    ).json()
    assert (
        client.delete(f"/foodstuffs/{draft_foodstuff['id']}").status_code
        == HTTPStatus.CONFLICT
    )
    assert (
        client.delete(
            f"/recipes/{draft_recipe_version['recipeLineageId']}/drafts/{draft_version['recipeVersionId']}"
        ).status_code
        == HTTPStatus.NO_CONTENT
    )
    assert (
        client.delete(f"/foodstuffs/{draft_foodstuff['id']}").status_code
        == HTTPStatus.NO_CONTENT
    )


@pytest.mark.usefixtures("signed_in_user")
def test_foodstuff_requires_unit(client: TestClient) -> None:
    payload = {"name": "Missing required values"}
    response = client.post("/foodstuffs", json=payload)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_CONTENT
    assert set(response.json()) == {"detail"}
    error = response.json()["detail"][0]
    assert error["loc"] == ["body", "unit"]
    assert error["type"] == "missing"
    assert error["input"] == payload


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("post", "/foodstuffs", {"name": "Oats", "unit": "G", "unexpected": True}),
        ("patch", "/foodstuffs/1", {"unexpected": True}),
    ],
)
@pytest.mark.usefixtures("signed_in_user")
def test_foodstuff_rejects_unknown_fields(
    client: TestClient, method: str, path: str, payload: dict
) -> None:
    response = client.request(method, path, json=payload)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_CONTENT
    error = response.json()["detail"][0]
    assert error["loc"] == ["body", "unexpected"]
    assert error["type"] == "extra_forbidden"


@pytest.mark.parametrize("field", ["name", "unit"])
@pytest.mark.usefixtures("signed_in_user")
def test_foodstuff_update_rejects_null_required_fields(
    client: TestClient, field: str
) -> None:
    response = client.patch("/foodstuffs/1", json={field: None})
    assert response.status_code == HTTPStatus.UNPROCESSABLE_CONTENT


@pytest.mark.usefixtures("signed_in_user")
def test_missing_foodstuff_returns_error_response(client: TestClient) -> None:
    response = client.get("/foodstuffs/999")
    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {"detail": "Foodstuff with id 999 not found"}
    assert (
        ErrorResponse.model_validate(response.json()).detail
        == response.json()["detail"]
    )


@pytest.mark.usefixtures("signed_in_user")
def test_duplicate_foodstuff_returns_error_response(client: TestClient) -> None:
    create_foodstuff(client, brand="Mill")
    response = client.post(
        "/foodstuffs", json={"name": "Oats", "brand": "Mill", "unit": "G"}
    )
    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json() == {
        "detail": "A foodstuff with the same name and brand already exists"
    }
    assert (
        ErrorResponse.model_validate(response.json()).detail
        == response.json()["detail"]
    )


@pytest.mark.parametrize(
    ("path", "method", "status"),
    [
        ("/foodstuffs/{foodstuff_id}", "get", 404),
        ("/foodstuffs", "post", 409),
        ("/foodstuffs/{foodstuff_id}", "patch", 404),
        ("/foodstuffs/{foodstuff_id}", "patch", 409),
        ("/foodstuffs/{foodstuff_id}", "delete", 404),
        ("/foodstuffs/{foodstuff_id}", "delete", 409),
    ],
)
def test_openapi_declares_foodstuff_error_responses(
    client: TestClient, path: str, method: str, status: int
) -> None:
    paths = client.get("/api/openapi.json").json()["paths"]
    response = paths[path][method]["responses"][str(status)]
    assert response["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ErrorResponse"
    }


def test_openapi_declares_empty_foodstuff_delete_response(client: TestClient) -> None:
    paths = client.get("/api/openapi.json").json()["paths"]
    assert (
        "content"
        not in paths["/foodstuffs/{foodstuff_id}"]["delete"]["responses"]["204"]
    )


@pytest.mark.usefixtures("signed_in_user")
def test_foodstuff_delete_returns_empty_response(client: TestClient) -> None:
    foodstuff = create_foodstuff(client)
    response = client.delete(f"/foodstuffs/{foodstuff['id']}")
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert response.content == b""


def test_openapi_declares_foodstuff_calories_as_nullable_number(
    client: TestClient,
) -> None:
    schemas = client.get("/api/openapi.json").json()["components"]["schemas"]
    assert schemas["FoodstuffOut"]["properties"]["kcal"]["anyOf"] == [
        {"type": "number", "minimum": 0},
        {"type": "null"},
    ]


@pytest.mark.usefixtures("signed_in_user")
def test_foodstuff_calories_are_returned_as_number(client: TestClient) -> None:
    foodstuff = create_foodstuff(client, kcal=370.5)
    assert isinstance(foodstuff["kcal"], (int, float))

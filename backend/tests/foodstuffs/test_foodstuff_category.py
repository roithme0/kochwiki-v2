from collections.abc import Callable
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from app.identity.schemas.user import UserOut
from tests.foodstuffs.helpers import create_foodstuff
from tests.recipes.helpers import recipe_presentation_payload, recipe_version_payload


@pytest.mark.parametrize(
    "value", ["FRUIT", None, pytest.param("omitted", id="omitted")]
)
@pytest.mark.usefixtures("signed_in_user")
def test_create_category_and_read(client: TestClient, value: str | None) -> None:
    payload: dict[str, object] = {"name": "Apple", "unit": "G"}
    if value != "omitted":
        payload["category"] = value
    response = client.post("/foodstuffs", json=payload)
    assert response.status_code == HTTPStatus.CREATED
    expected = None if value == "omitted" else value
    assert response.json()["category"] == expected
    assert client.get("/foodstuffs").json()[0]["category"] == expected
    assert (
        client.get(f"/foodstuffs/{response.json()['id']}").json()["category"]
        == expected
    )


@pytest.mark.usefixtures("signed_in_user")
def test_patch_changes_preserves_and_clears_category(client: TestClient) -> None:
    food = create_foodstuff(client, category="FRUIT")
    path = f"/foodstuffs/{food['id']}"
    for payload, expected in [
        ({"category": "FROZEN"}, "FROZEN"),
        ({"details": "raw"}, "FROZEN"),
        ({"category": None}, None),
    ]:
        response = client.patch(path, json=payload)
        assert response.status_code == HTTPStatus.OK
        assert response.json()["category"] == expected
        assert client.get(path).json()["category"] == expected


@pytest.mark.parametrize("invalid", ["UNKNOWN", 42, ["FRUIT"], {"value": "FRUIT"}])
@pytest.mark.usefixtures("signed_in_user")
def test_invalid_category_rejected_without_write(
    client: TestClient, invalid: object
) -> None:
    food = create_foodstuff(client, category="FRUIT")
    path = f"/foodstuffs/{food['id']}"
    assert (
        client.post(
            "/foodstuffs", json={"name": "Other", "unit": "G", "category": invalid}
        ).status_code
        == HTTPStatus.UNPROCESSABLE_CONTENT
    )
    assert (
        client.patch(path, json={"category": invalid}).status_code
        == HTTPStatus.UNPROCESSABLE_CONTENT
    )
    assert client.get(path).json()["category"] == "FRUIT"
    assert len(client.get("/foodstuffs").json()) == 1


def test_category_does_not_change_ownership_or_identity(
    client: TestClient, sign_in: Callable[[TestClient], UserOut]
) -> None:
    sign_in(client)
    food = create_foodstuff(client, category="FRUIT")
    assert (
        client.post(
            "/foodstuffs", json={"name": "Oats", "unit": "G", "category": "FROZEN"}
        ).status_code
        == HTTPStatus.CONFLICT
    )
    sign_in(client)
    assert (
        client.patch(f"/foodstuffs/{food['id']}", json={"category": None}).status_code
        == HTTPStatus.FORBIDDEN
    )
    assert client.get(f"/foodstuffs/{food['id']}").json()["category"] == "FRUIT"


@pytest.mark.usefixtures("signed_in_user")
def test_recipe_reads_current_category_and_keeps_index(client: TestClient) -> None:
    food = create_foodstuff(client, category="FRUIT")
    second = create_foodstuff(client, name="Frozen pear", category="FROZEN")
    ingredient = {"index": 7, "amount": 100, "foodstuffId": food["id"]}
    second_ingredient = {"index": 2, "amount": 50, "foodstuffId": second["id"]}
    ingredients = [ingredient, second_ingredient]
    steps = [{"index": 8, "description": "Serve"}, {"index": 2, "description": "Cook"}]
    response = client.post(
        "/recipes",
        json=recipe_version_payload(
            "Recipe",
            ingredients=ingredients,
            steps=steps,
        ),
    )
    assert response.status_code == HTTPStatus.CREATED
    recipe = response.json()
    assert (
        client.post(
            f"/recipes/{recipe['recipeLineageId']}/publish",
            json=recipe_version_payload("Updated", ingredients=ingredients),
        ).status_code
        == HTTPStatus.OK
    )
    assert (
        client.patch(
            f"/foodstuffs/{food['id']}", json={"category": "VEGETABLES"}
        ).status_code
        == HTTPStatus.OK
    )
    old = client.get(
        f"/recipes/{recipe['recipeLineageId']}/versions/{recipe['recipeVersionId']}"
    )
    resolved = client.post(
        "/recipe-presentations/resolve",
        json=recipe_presentation_payload(ingredients=ingredients, steps=steps),
    )
    assert old.status_code == HTTPStatus.OK
    assert resolved.status_code == HTTPStatus.OK
    for response in (old, resolved):
        assert [step["index"] for step in response.json()["steps"]] == [2, 8]
        assert [
            (item["index"], item["foodstuff"]["category"])
            for item in response.json()["ingredients"]
        ] == [(2, "FROZEN"), (7, "VEGETABLES")]

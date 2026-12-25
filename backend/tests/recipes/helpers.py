from http import HTTPStatus

from fastapi.testclient import TestClient


def recipe_version_payload(
    name: str, foodstuff_id: object | None = None, **overrides: object
) -> dict[str, object]:
    payload: dict[str, object] = {
        "name": name,
        "servings": 2,
        "preptime": 10,
        "ingredients": [],
        "steps": [{"index": 1, "description": "Cook"}],
    }
    if foodstuff_id is not None:
        payload["ingredients"] = [
            {"index": 1, "amount": 100, "foodstuffId": foodstuff_id}
        ]
    payload.update(overrides)
    return payload


def create_recipe(
    client: TestClient, name: str, foodstuff_id: object | None = None
) -> dict[str, object]:
    response = client.post("/recipes", json=recipe_version_payload(name, foodstuff_id))
    assert response.status_code == HTTPStatus.CREATED
    return response.json()


def recipe_presentation_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "servings": 2,
        "preptime": 20,
        "ingredients": [],
        "steps": [{"index": 1, "description": "Cook"}],
    }
    payload.update(overrides)
    return payload

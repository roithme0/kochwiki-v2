from http import HTTPStatus

from fastapi.testclient import TestClient


def create_foodstuff(client: TestClient, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "name": "Oats",
        "brand": "",
        "unit": "G",
        "kcal": 370,
        "carbs": 60,
        "protein": 13,
        "fat": 7,
        "fiber": None,
    }
    payload.update(overrides)
    response = client.post("/foodstuffs", json=payload)
    assert response.status_code == HTTPStatus.CREATED
    return response.json()

from http import HTTPStatus

from fastapi.testclient import TestClient

from tests.foodstuffs.nutrient_helpers import assert_numeric_contract


def test_cited_foodstuff_detail_numeric_contract(
    client: TestClient, cited_food: dict
) -> None:
    response = client.get(f"/foodstuffs/{cited_food['id']}")
    assert response.status_code == HTTPStatus.OK
    assert_numeric_contract(response.json())


def test_cited_foodstuff_list_numeric_contract(
    client: TestClient, cited_food: dict
) -> None:
    response = client.get("/foodstuffs")
    assert response.status_code == HTTPStatus.OK
    body = next(item for item in response.json() if item["id"] == cited_food["id"])
    assert_numeric_contract(body)


def test_cited_foodstuff_patch_numeric_contract(
    client: TestClient, cited_food: dict
) -> None:
    response = client.patch(f"/foodstuffs/{cited_food['id']}", json={"fat": 8})
    assert response.status_code == HTTPStatus.OK
    assert_numeric_contract(response.json(), fat=8)

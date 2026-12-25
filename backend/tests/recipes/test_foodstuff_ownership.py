from collections.abc import Callable
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

from app.identity.schemas.user import UserOut
from tests.foodstuffs.helpers import create_foodstuff
from tests.recipes.helpers import recipe_version_payload


@pytest.mark.parametrize("foreign", [False, True], ids=["unknown", "another user"])
def test_recipe_rejects_unavailable_foodstuff(
    client: TestClient,
    sign_in: Callable[[TestClient], UserOut],
    foreign: bool,
) -> None:
    sign_in(client)
    foodstuff = create_foodstuff(client)
    sign_in(client)
    foodstuff_id = foodstuff["id"] if foreign else 999999
    response = client.post(
        "/recipes", json=recipe_version_payload("Soup", foodstuff_id)
    )
    assert response.status_code == (
        HTTPStatus.FORBIDDEN if foreign else HTTPStatus.NOT_FOUND
    )

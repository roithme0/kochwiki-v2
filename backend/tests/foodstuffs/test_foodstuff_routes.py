from collections.abc import Iterator
from http import HTTPStatus
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflictError,
    DomainError,
    ForbiddenError,
    NotFoundError,
)
from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.routes import foodstuffs as routes
from app.foodstuffs.schemas.foodstuff import FoodstuffCreate, FoodstuffUpdate
from app.identity.dependencies import require_current_user
from app.identity.models.user import User
from app.infrastructure.database.session import get_db, get_write_db


@pytest.fixture
def route_dependencies(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[User, Session]]:
    user = User(id=42)
    session = Session()
    monkeypatch.setitem(client.app.dependency_overrides, get_db, lambda: session)
    monkeypatch.setitem(client.app.dependency_overrides, get_write_db, lambda: session)
    monkeypatch.setitem(
        client.app.dependency_overrides, require_current_user, lambda: user
    )
    try:
        yield user, session
    finally:
        session.close()


def expected_foodstuff_json(item: Foodstuff) -> dict[str, object]:
    return {
        "id": item.id,
        "imageId": item.image_id,
        "name": item.name,
        "brand": item.brand,
        "details": item.details,
        "unit": item.unit.value,
        "unitVerbose": item.unit.verbose_name,
        "kcal": item.kcal,
        "carbs": item.carbs,
        "protein": item.protein,
        "fat": item.fat,
        "fiber": item.fiber,
        "recipeVersionIds": [],
    }


@pytest.mark.parametrize("names", [[], ["Oats", "Milk"]])
def test_list_foodstuffs_returns_service_results_for_current_user(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    route_dependencies: tuple[User, Session],
    names: list[str],
) -> None:
    user, session = route_dependencies
    items = [
        Foodstuff(id=index, owner_id=user.id, name=name, unit=Unit.G, ingredients=[])
        for index, name in enumerate(names, start=1)
    ]
    list_foodstuffs = Mock(return_value=items)
    monkeypatch.setattr(routes.foodstuffs, "list_foodstuffs", list_foodstuffs)
    response = client.get("/foodstuffs")

    assert response.status_code == HTTPStatus.OK
    assert response.json() == [expected_foodstuff_json(item) for item in items]
    list_foodstuffs.assert_called_once_with(session, owner_id=user.id)


@pytest.mark.parametrize(("owner_id", "is_owner"), [(42, True), (99, False)])
def test_get_foodstuff_reports_whether_current_user_owns_it(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    route_dependencies: tuple[User, Session],
    owner_id: int,
    is_owner: bool,
) -> None:
    _, session = route_dependencies
    item = Foodstuff(id=7, owner_id=owner_id, name="Oats", unit=Unit.G, ingredients=[])
    get_foodstuff = Mock(return_value=item)
    monkeypatch.setattr(routes.foodstuffs, "get_foodstuff", get_foodstuff)
    response = client.get("/foodstuffs/7")

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {**expected_foodstuff_json(item), "isOwner": is_owner}
    get_foodstuff.assert_called_once_with(session, 7)


def test_get_foodstuff_returns_not_found(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    route_dependencies: tuple[User, Session],
) -> None:
    _, session = route_dependencies
    foodstuff_id = 7
    get_foodstuff = Mock(side_effect=NotFoundError("Foodstuff not found"))
    monkeypatch.setattr(routes.foodstuffs, "get_foodstuff", get_foodstuff)

    response = client.get(f"/foodstuffs/{foodstuff_id}")

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {"detail": "Foodstuff not found"}
    get_foodstuff.assert_called_once_with(session, foodstuff_id)


def test_post_foodstuff_creates_for_current_user(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    route_dependencies: tuple[User, Session],
) -> None:
    user, session = route_dependencies
    item = Foodstuff(id=7, owner_id=user.id, name="Oats", unit=Unit.G, ingredients=[])
    create_foodstuff = Mock(return_value=item)
    monkeypatch.setattr(routes.foodstuffs, "create_foodstuff", create_foodstuff)

    response = client.post(
        "/foodstuffs", json={"name": item.name, "unit": item.unit.value}
    )

    assert response.status_code == HTTPStatus.CREATED
    assert response.json() == expected_foodstuff_json(item)
    create_foodstuff.assert_called_once_with(
        session, FoodstuffCreate(name=item.name, unit=item.unit), owner_id=user.id
    )


def test_post_foodstuff_rejects_missing_name(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    route_dependencies: tuple[User, Session],
) -> None:
    create_foodstuff = Mock()
    monkeypatch.setattr(routes.foodstuffs, "create_foodstuff", create_foodstuff)

    response = client.post("/foodstuffs", json={"unit": "G"})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_CONTENT
    create_foodstuff.assert_not_called()


@pytest.mark.parametrize(
    ("error_type", "status"),
    [
        (ForbiddenError, HTTPStatus.FORBIDDEN),
        (NotFoundError, HTTPStatus.NOT_FOUND),
        (ConflictError, HTTPStatus.CONFLICT),
    ],
)
def test_post_foodstuff_returns_service_errors(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    route_dependencies: tuple[User, Session],
    error_type: type[DomainError],
    status: HTTPStatus,
) -> None:
    create_foodstuff = Mock(side_effect=error_type("Service error"))
    monkeypatch.setattr(routes.foodstuffs, "create_foodstuff", create_foodstuff)

    response = client.post("/foodstuffs", json={"name": "Oats", "unit": "G"})

    assert response.status_code == status
    assert response.json() == {"detail": "Service error"}


def test_patch_foodstuff_updates_for_current_user(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    route_dependencies: tuple[User, Session],
) -> None:
    user, session = route_dependencies
    item = Foodstuff(id=7, owner_id=user.id, name="Oats", unit=Unit.G, ingredients=[])
    update_foodstuff = Mock(return_value=item)
    monkeypatch.setattr(routes.foodstuffs, "update_foodstuff", update_foodstuff)

    response = client.patch(f"/foodstuffs/{item.id}", json={"name": item.name})

    assert response.status_code == HTTPStatus.OK
    assert response.json() == expected_foodstuff_json(item)
    update_foodstuff.assert_called_once_with(
        session, item.id, FoodstuffUpdate(name=item.name), owner_id=user.id
    )
    assert update_foodstuff.call_args.args[2].model_fields_set == {"name"}


def test_patch_foodstuff_rejects_null_name(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    route_dependencies: tuple[User, Session],
) -> None:
    update_foodstuff = Mock()
    monkeypatch.setattr(routes.foodstuffs, "update_foodstuff", update_foodstuff)

    response = client.patch("/foodstuffs/7", json={"name": None})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_CONTENT
    update_foodstuff.assert_not_called()


@pytest.mark.parametrize(
    ("error_type", "status"),
    [
        (ForbiddenError, HTTPStatus.FORBIDDEN),
        (NotFoundError, HTTPStatus.NOT_FOUND),
        (ConflictError, HTTPStatus.CONFLICT),
    ],
)
def test_patch_foodstuff_returns_service_errors(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    route_dependencies: tuple[User, Session],
    error_type: type[DomainError],
    status: HTTPStatus,
) -> None:
    update_foodstuff = Mock(side_effect=error_type("Service error"))
    monkeypatch.setattr(routes.foodstuffs, "update_foodstuff", update_foodstuff)

    response = client.patch("/foodstuffs/7", json={"name": "Oats"})

    assert response.status_code == status
    assert response.json() == {"detail": "Service error"}


def test_delete_foodstuff_deletes_for_current_user(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    route_dependencies: tuple[User, Session],
) -> None:
    user, session = route_dependencies
    foodstuff_id = 7
    delete_foodstuff = Mock()
    monkeypatch.setattr(routes.foodstuffs, "delete_foodstuff", delete_foodstuff)

    response = client.delete(f"/foodstuffs/{foodstuff_id}")

    assert response.status_code == HTTPStatus.NO_CONTENT
    assert response.content == b""
    delete_foodstuff.assert_called_once_with(session, foodstuff_id, owner_id=user.id)


@pytest.mark.parametrize(
    ("error_type", "status"),
    [
        (ForbiddenError, HTTPStatus.FORBIDDEN),
        (NotFoundError, HTTPStatus.NOT_FOUND),
        (ConflictError, HTTPStatus.CONFLICT),
    ],
)
def test_delete_foodstuff_returns_service_errors(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    route_dependencies: tuple[User, Session],
    error_type: type[DomainError],
    status: HTTPStatus,
) -> None:
    delete_foodstuff = Mock(side_effect=error_type("Service error"))
    monkeypatch.setattr(routes.foodstuffs, "delete_foodstuff", delete_foodstuff)

    response = client.delete("/foodstuffs/7")

    assert response.status_code == status
    assert response.json() == {"detail": "Service error"}

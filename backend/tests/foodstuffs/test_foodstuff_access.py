from collections.abc import Callable
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update

from app.foodstuffs.schemas.foodstuff import FoodstuffOut
from app.foodstuffs.services.foodstuffs import foodstuff_out, list_foodstuffs
from app.identity.config import SESSION_COOKIE, SESSION_LIFETIME
from app.identity.models.application_session import ApplicationSession
from app.identity.schemas.user import UserOut
from app.identity.services.sessions import secret_hash
from app.infrastructure.database.session import SessionLocal

OPERATIONS: list[tuple[str, str, int]] = [
    ("GET", "/foodstuffs", 200),
    ("GET", "/foodstuffs/{foodstuff_id}", 200),
    ("POST", "/foodstuffs", 201),
    ("PATCH", "/foodstuffs/{foodstuff_id}", 200),
    ("DELETE", "/foodstuffs/{foodstuff_id}", 204),
]


def payload_for(method: str) -> dict[str, object] | None:
    if method == "POST":
        return {"name": "New foodstuff", "unit": "G"}
    if method == "PATCH":
        return {"name": "Updated foodstuff", "kcal": 123}
    return None


@pytest.fixture
def shared_foodstuff(authenticated_client: TestClient) -> FoodstuffOut:
    response = authenticated_client.post(
        "/foodstuffs", json={"name": "Oats", "brand": "Mill", "unit": "G"}
    )
    assert response.status_code == HTTPStatus.CREATED
    return FoodstuffOut.model_validate(response.json())


@pytest.mark.parametrize(("method", "path", "status"), OPERATIONS)
def test_missing_session_prevents_foodstuff_access_and_mutation(
    client: TestClient,
    shared_foodstuff: FoodstuffOut,
    signed_in_user: UserOut,
    method: str,
    path: str,
    status: int,
) -> None:
    client.cookies.clear()
    response = client.request(
        method,
        path.format(foodstuff_id=shared_foodstuff.id),
        json=payload_for(method),
        headers={"X-Application-User": f"kochwiki:{signed_in_user.id}"},
    )
    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {"detail": "Authentication required."}
    assert response.headers["cache-control"] == "no-store"
    assert "Max-Age=0" in response.headers["set-cookie"]
    with SessionLocal() as session:
        assert [
            foodstuff_out(item)
            for item in list_foodstuffs(session, owner_id=signed_in_user.id)
        ] == [shared_foodstuff]


@pytest.mark.parametrize(("method", "path", "status"), OPERATIONS)
def test_other_users_can_read_but_not_mutate_foodstuffs_and_renew_sessions(
    client: TestClient,
    shared_foodstuff: FoodstuffOut,
    signed_in_user: UserOut,
    sign_in: Callable[[TestClient], UserOut],
    method: str,
    path: str,
    status: int,
) -> None:
    caller = sign_in(client)
    assert caller.id != signed_in_user.id
    secret = client.cookies.get(SESSION_COOKIE, path="/")
    with SessionLocal.begin() as session:
        previous_activity = session.scalar(
            update(ApplicationSession)
            .where(
                ApplicationSession.secret_hash == secret_hash(secret),
            )
            .values(last_activity_at=func.statement_timestamp() - SESSION_LIFETIME / 2)
            .returning(ApplicationSession.last_activity_at)
        )
    assert previous_activity is not None
    response = client.request(
        method, path.format(foodstuff_id=shared_foodstuff.id), json=payload_for(method)
    )
    assert response.status_code == (
        HTTPStatus.FORBIDDEN if method in {"PATCH", "DELETE"} else status
    )
    if method not in {"PATCH", "DELETE"}:
        assert response.headers["cache-control"] == "no-store"
        assert "HttpOnly" in response.headers["set-cookie"]
        assert "Max-Age=0" not in response.headers["set-cookie"]
    with SessionLocal() as session:
        renewed_activity = session.scalar(
            select(ApplicationSession.last_activity_at).where(
                ApplicationSession.secret_hash == secret_hash(secret),
            )
        )
        saved = [
            foodstuff_out(item)
            for item in list_foodstuffs(session, owner_id=signed_in_user.id)
        ]
    assert renewed_activity is not None
    assert renewed_activity > previous_activity
    assert saved == [shared_foodstuff]
    if method == "POST":
        created = FoodstuffOut.model_validate(response.json())
        assert created.name == "New foodstuff"
        with SessionLocal() as session:
            assert [
                foodstuff_out(item)
                for item in list_foodstuffs(session, owner_id=caller.id)
            ] == [created]
    elif method == "GET":
        assert response.json() == (
            {**shared_foodstuff.model_dump(mode="json"), "isOwner": False}
            if "{foodstuff_id}" in path
            else []
        )


def test_own_mutation_retains_domain_constraints(
    client: TestClient,
    shared_foodstuff: FoodstuffOut,
    sign_in: Callable[[TestClient], UserOut],
) -> None:
    recipe = client.post(
        "/recipes",
        json={
            "name": "Porridge",
            "servings": 1,
            "ingredients": [
                {"index": 1, "amount": 100, "foodstuffId": shared_foodstuff.id}
            ],
        },
    )
    assert recipe.status_code == HTTPStatus.CREATED
    path = f"/foodstuffs/{shared_foodstuff.id}"
    assert client.patch(path, json={"kcal": 123}).status_code == HTTPStatus.OK
    lineage = recipe.json()["recipeLineageId"]
    assert (
        client.get(f"/recipes/{lineage}").json()["ingredients"][0]["foodstuff"]["kcal"]
        == 123
    )
    assert client.delete(path).status_code == HTTPStatus.CONFLICT
    assert (
        client.post(
            "/foodstuffs", json={"name": "Oats", "brand": "Mill", "unit": "G"}
        ).status_code
        == HTTPStatus.CONFLICT
    )
    assert (
        client.patch(path, json={"name": None}).status_code
        == HTTPStatus.UNPROCESSABLE_CONTENT
    )
    assert client.get("/foodstuffs/999").status_code == HTTPStatus.NOT_FOUND
    assert (
        client.patch("/foodstuffs/999", json={"name": "Missing"}).status_code
        == HTTPStatus.NOT_FOUND
    )
    assert client.delete("/foodstuffs/999").status_code == HTTPStatus.NOT_FOUND


@pytest.mark.parametrize(("method", "path", "status"), OPERATIONS)
def test_foodstuffs_require_configured_login(
    client: TestClient,
    method: str,
    path: str,
    status: int,
) -> None:
    response = client.request(
        method, path.format(foodstuff_id=1), json=payload_for(method)
    )
    assert response.status_code == HTTPStatus.SERVICE_UNAVAILABLE


@pytest.mark.parametrize(("method", "path", "status"), OPERATIONS)
def test_foodstuff_contract_declares_authentication(
    client: TestClient,
    method: str,
    path: str,
    status: int,
) -> None:
    operation = client.get("/api/openapi.json").json()["paths"][path][method.lower()]
    assert operation["security"] == [{"APIKeyCookie": []}]
    for code in ("401", "503"):
        assert operation["responses"][code]["content"]["application/json"][
            "schema"
        ] == {
            "$ref": "#/components/schemas/ErrorResponse",
        }


def test_detail_reports_owner_without_changing_base_contract(
    authenticated_client: TestClient, shared_foodstuff: FoodstuffOut
) -> None:
    detail = authenticated_client.get(f"/foodstuffs/{shared_foodstuff.id}")
    assert detail.status_code == HTTPStatus.OK
    assert detail.json() == {
        **shared_foodstuff.model_dump(mode="json"),
        "isOwner": True,
    }
    assert "isOwner" not in authenticated_client.get("/foodstuffs").json()[0]
    patched = authenticated_client.patch(
        f"/foodstuffs/{shared_foodstuff.id}", json={"name": "Updated"}
    )
    assert patched.status_code == HTTPStatus.OK
    assert "isOwner" not in patched.json()

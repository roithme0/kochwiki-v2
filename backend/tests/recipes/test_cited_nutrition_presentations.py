from collections.abc import Iterator
from datetime import date
from http import HTTPStatus
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event

from app.foodstuffs.models.foodstuff import Foodstuff
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal, engine
from app.recipes.schemas.proposal import RecipeProposalCreate
from app.recipes.schemas.recipe import RecipePresentationResolve, RecipeVersionWrite
from app.recipes.services import recipes
from app.recipes.services.proposal_presentations import (
    resolve_recipe_proposal_presentation,
)
from app.recipes.services.proposal_store import RecipeProposalStore
from tests.foodstuffs.helpers import create_foodstuff
from tests.nutrient_assertions import assert_no_citations
from tests.recipes.helpers import recipe_version_payload

EXPECTED_NUTRITION = {
    "kcal": {"status": "minimum", "value": 205},
    "carbs": {"status": "exact", "value": 70},
    "protein": {"status": "minimum", "value": 0},
    "fat": {"status": "unknown", "value": None},
    "fiber": {"status": "unknown", "value": None},
}


@pytest.fixture
def cited_ingredients(
    client: TestClient, signed_in_user: UserOut
) -> list[dict[str, int]]:
    known = create_foodstuff(client, protein=0, fat=None)
    partial = create_foodstuff(
        client, name="Partial", kcal=None, protein=None, fat=None
    )
    piece = create_foodstuff(
        client,
        name="Piece",
        unit="PIECE",
        kcal=20,
        carbs=10,
        protein=0,
        fat=None,
        fiber=None,
    )
    with SessionLocal.begin() as session:
        item = session.get(Foodstuff, known["id"])
        assert item is not None
        row = next(row for row in item.nutrients if row.nutrient == "kcal")
        row.source_url = "https://example.test/label"
        row.source_consulted_on = date(2024, 1, 1)
        row.source_category = "manufacturer"
        row.is_estimate = False
    return [
        {"index": 1, "amount": 100, "foodstuffId": known["id"]},
        {"index": 2, "amount": 100, "foodstuffId": partial["id"]},
        {"index": 3, "amount": 2, "foodstuffId": piece["id"]},
    ]


@pytest.fixture
def nutrient_statements() -> Iterator[list[str]]:
    statements: list[str] = []

    def record(
        conn: object,
        cursor: object,
        statement: str,
        parameters: object,
        context: object,
        executemany: bool,
    ) -> None:
        if (
            statement.lstrip().upper().startswith("SELECT")
            and "foodstuff_nutrient" in statement.lower()
        ):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", record)


@pytest.fixture
def saved_cited_recipe(
    client: TestClient, cited_ingredients: list[dict[str, int]]
) -> dict:
    response = client.post(
        "/recipes", json=recipe_version_payload("Parity", ingredients=cited_ingredients)
    )
    assert response.status_code == HTTPStatus.CREATED
    return response.json()


def assert_nutrition(body: dict) -> None:
    assert {field: body[field] for field in EXPECTED_NUTRITION} == EXPECTED_NUTRITION
    assert_no_citations(body)


def test_recipe_write_batches_nutrient_reads(
    signed_in_user: UserOut,
    cited_ingredients: list[dict[str, int]],
    nutrient_statements: list[str],
) -> None:
    payload = RecipeVersionWrite.model_validate(
        recipe_version_payload("Parity", ingredients=cited_ingredients)
    )
    nutrient_statements.clear()
    with SessionLocal.begin() as session:
        body = recipes.recipe_version_out(
            recipes.create_recipe(session, payload, owner_id=signed_in_user.id)
        ).model_dump(mode="json")
    assert 0 < len(nutrient_statements) <= 2
    assert_nutrition(body)


def test_recipe_detail_batches_nutrient_reads(
    saved_cited_recipe: dict, nutrient_statements: list[str]
) -> None:
    nutrient_statements.clear()
    with SessionLocal() as session:
        body = recipes.recipe_version_out(
            recipes.get_active_recipe_version(
                session, UUID(saved_cited_recipe["recipeLineageId"])
            )
        ).model_dump(mode="json")
    assert 0 < len(nutrient_statements) <= 2
    assert_nutrition(body)


def test_recipe_preview_batches_nutrient_reads(
    signed_in_user: UserOut,
    cited_ingredients: list[dict[str, int]],
    nutrient_statements: list[str],
) -> None:
    payload = RecipePresentationResolve.model_validate(
        {"servings": 2, "preptime": 10, "ingredients": cited_ingredients, "steps": []}
    )
    nutrient_statements.clear()
    with SessionLocal() as session:
        body = recipes.resolve_recipe_presentation(
            session, payload, owner_id=signed_in_user.id
        ).model_dump(mode="json")
    assert 0 < len(nutrient_statements) <= 2
    assert_nutrition(body)


def test_recipe_list_cited_nutrition(
    client: TestClient, saved_cited_recipe: dict
) -> None:
    response = client.get("/recipes")
    assert response.status_code == HTTPStatus.OK
    body = next(
        item
        for item in response.json()
        if item["recipeLineageId"] == saved_cited_recipe["recipeLineageId"]
    )
    assert_nutrition(body)


def test_cited_foodstuff_proposal_presentation_and_batched_reads(
    client: TestClient,
    signed_in_user: UserOut,
    cited_ingredients: list[dict[str, int]],
    nutrient_statements: list[str],
) -> None:
    ingredients = cited_ingredients
    saved = client.post(
        "/recipes", json=recipe_version_payload("Parity", ingredients=ingredients)
    )
    assert saved.status_code == HTTPStatus.CREATED
    statements = nutrient_statements
    statements.clear()
    expected = EXPECTED_NUTRITION
    proposal = RecipeProposalCreate.model_validate(
        {
            "sourceRecipeVersionId": saved.json()["recipeVersionId"],
            "recipe": {
                "name": "Parity",
                "servings": 2,
                "preptime": 10,
                "ingredients": [
                    {
                        "index": item["index"],
                        "amount": item["amount"],
                        "foodstuff": {
                            "kind": "existing",
                            "foodstuffId": item["foodstuffId"],
                        },
                    }
                    for item in ingredients
                ],
                "steps": [],
            },
        }
    )
    with SessionLocal() as session:
        store = RecipeProposalStore()
        stored = store.create(session, proposal, user_id=signed_in_user.id)
        presented = resolve_recipe_proposal_presentation(
            session, store, stored.proposalId, user_id=signed_in_user.id
        ).model_dump(mode="json")
    assert 0 < len(statements) <= 2
    assert {field: presented[field] for field in expected} == expected
    assert_no_citations(presented)

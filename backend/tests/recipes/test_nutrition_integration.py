import json
from decimal import Decimal
from http import HTTPStatus
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import Connection

from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal, engine
from app.recipes.models.recipe import RecipeVersion
from app.recipes.schemas.proposal import RecipeProposalCreate
from app.recipes.services.nutrition import NutrientResult, NutritionSummary
from app.recipes.services.proposal_presentations import (
    resolve_recipe_proposal_presentation,
)
from app.recipes.services.proposal_store import RecipeProposalStore
from app.recipes.services.recipes import recipe_version_out
from tests.foodstuffs.helpers import create_foodstuff
from tests.recipes.helpers import create_recipe, recipe_version_payload


def test_versions_recalculate_after_related_foodstuff_refresh(
    client: TestClient, signed_in_user: UserOut
) -> None:
    food = create_foodstuff(client)
    old = create_recipe(client, "Old", food["id"])
    published = client.post(
        f"/recipes/{old['recipeLineageId']}/publish",
        json=recipe_version_payload("New", food["id"], servings=4),
    )
    assert published.status_code == HTTPStatus.OK
    with SessionLocal() as session:
        versions = [
            session.get(RecipeVersion, UUID(str(version)))
            for version in (old["recipeVersionId"], published.json()["recipeVersionId"])
        ]
        assert all(version is not None for version in versions)
        historical, current = versions
        assert historical is not None and current is not None

        def expected(kcal: str, carbs: str, protein: str, fat: str) -> NutritionSummary:
            return NutritionSummary(
                NutrientResult("exact", Decimal(kcal)),
                NutrientResult("exact", Decimal(carbs)),
                NutrientResult("exact", Decimal(protein)),
                NutrientResult("exact", Decimal(fat)),
                NutrientResult("unknown", None),
            )

        assert historical.nutrition_per_serving() == expected("185", "30", "6.5", "3.5")
        assert current.nutrition_per_serving() == expected("92.5", "15", "3.25", "1.75")
        assert (
            client.patch(f"/foodstuffs/{food['id']}", json={"kcal": 400}).status_code
            == HTTPStatus.OK
        )
        session.refresh(historical.ingredients[0].foodstuff)
        writes: list[str] = []

        def record(
            conn: Connection,
            cursor: object,
            statement: str,
            parameters: object,
            context: object,
            executemany: bool,
        ) -> None:
            if statement.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE")):
                writes.append(statement)

        event.listen(engine, "before_cursor_execute", record)
        try:
            assert historical.nutrition_per_serving() == expected(
                "200", "30", "6.5", "3.5"
            )
            assert current.nutrition_per_serving() == expected(
                "100", "15", "3.25", "1.75"
            )
            assert not session.new and not session.dirty and not session.deleted
            assert not writes
        finally:
            event.remove(engine, "before_cursor_execute", record)


def test_saved_mapper_uses_each_domain_summary_field(
    client: TestClient, signed_in_user: UserOut, monkeypatch: pytest.MonkeyPatch
) -> None:
    saved = create_recipe(client, "Mapper")
    summary = NutritionSummary(
        NutrientResult("exact", Decimal(11)),
        NutrientResult("minimum", Decimal(22)),
        NutrientResult("unknown", None),
        NutrientResult("exact", Decimal(44)),
        NutrientResult("minimum", Decimal(55)),
    )
    monkeypatch.setattr(RecipeVersion, "nutrition_per_serving", lambda self: summary)
    with SessionLocal() as session:
        version = session.get(RecipeVersion, UUID(str(saved["recipeVersionId"])))
        assert version is not None
        result = recipe_version_out(version).model_dump(mode="json")
    assert [
        result[field] for field in ("kcal", "carbs", "protein", "fat", "fiber")
    ] == [
        {"status": "exact", "value": 11},
        {"status": "minimum", "value": 22},
        {"status": "unknown", "value": None},
        {"status": "exact", "value": 44},
        {"status": "minimum", "value": 55},
    ]


def test_saved_editor_and_proposal_presentations_match(
    client: TestClient, signed_in_user: UserOut
) -> None:
    from datetime import date

    from app.foodstuffs.models.foodstuff import Foodstuff
    from tests.nutrient_assertions import assert_no_citations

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
        item = session.get_one(Foodstuff, known["id"])
        row = next(row for row in item.nutrients if row.nutrient == "kcal")
        row.source_url = "https://example.test/label"
        row.source_consulted_on = date(2024, 1, 1)
        row.source_category = "manufacturer"
        row.is_estimate = False
    ingredients = [
        {"index": 1, "amount": 100, "foodstuffId": known["id"]},
        {"index": 2, "amount": 100, "foodstuffId": partial["id"]},
        {"index": 3, "amount": 2, "foodstuffId": piece["id"]},
    ]
    saved = client.post(
        "/recipes", json=recipe_version_payload("Parity", ingredients=ingredients)
    ).json()
    editor = client.post(
        "/recipe-presentations/resolve",
        json={"servings": 2, "preptime": 10, "ingredients": ingredients, "steps": []},
    )
    assert editor.status_code == HTTPStatus.OK
    expected = {
        "kcal": {"status": "minimum", "value": 205},
        "carbs": {"status": "exact", "value": 70},
        "protein": {"status": "minimum", "value": 0},
        "fat": {"status": "unknown", "value": None},
        "fiber": {"status": "unknown", "value": None},
    }
    proposal = RecipeProposalCreate.model_validate(
        {
            "sourceRecipeVersionId": saved["recipeVersionId"],
            "recipe": {
                "name": "Parity",
                "servings": 2,
                "preptime": 10,
                "ingredients": [
                    {
                        "index": 1,
                        "amount": 100,
                        "foodstuff": {"kind": "existing", "foodstuffId": known["id"]},
                    },
                    {
                        "index": 2,
                        "amount": 100,
                        "foodstuff": {
                            "kind": "temporary",
                            "definition": {
                                "name": "Partial",
                                "unit": "G",
                                "kcal": None,
                                "carbs": 60,
                                "protein": None,
                                "fat": None,
                                "fiber": None,
                            },
                        },
                    },
                    {
                        "index": 3,
                        "amount": 2,
                        "foodstuff": {"kind": "existing", "foodstuffId": piece["id"]},
                    },
                ],
                "steps": [],
            },
        }
    )
    with SessionLocal() as session:
        store = RecipeProposalStore()
        stored = store.create(session, proposal, user_id=signed_in_user.id)
        result = json.loads(
            resolve_recipe_proposal_presentation(
                session, store, stored.proposalId, user_id=signed_in_user.id
            ).model_dump_json()
        )
    for body in (
        saved,
        client.get(f"/recipes/{saved['recipeLineageId']}").json(),
        editor.json(),
        result,
    ):
        assert {field: body[field] for field in expected} == expected
        assert_no_citations(body)
        for field in expected:
            value = body[field]["value"]
            if value is not None:
                assert isinstance(value, (int, float)) and not isinstance(value, bool)

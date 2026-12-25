from collections.abc import Callable
from datetime import date
from decimal import Decimal
from http import HTTPStatus

import pytest

from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.models.foodstuff_nutrient import FoodstuffNutrient
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.schemas.foodstuff import FoodstuffUpdate
from app.foodstuffs.services.foodstuffs import update_foodstuff
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal


@pytest.mark.parametrize(
    ("unit", "amount", "expected"),
    [(Unit.G, 50, "0.5"), (Unit.ML, 50, "0.5"), (Unit.PIECE, 2, "2")],
)
def test_unit_patch_changes_nutrition_basis_without_conversion(
    provider_user: Callable[[str], UserOut], unit: Unit, amount: int, expected: str
) -> None:
    from app.recipes.services.nutrition import (
        ResolvedNutritionIngredient,
        nutrition_per_serving,
    )

    owner = provider_user("Owner")
    with SessionLocal.begin() as session:
        item = Foodstuff(
            name="Oats",
            unit=Unit.ML if unit == Unit.G else Unit.G,
            owner_id=owner.id,
            nutrients=[
                FoodstuffNutrient(
                    nutrient=key,
                    value=Decimal(value),
                    source_url=f"https://example.test/{key}",
                    source_consulted_on=date(2024, 1, 1),
                    source_category="manufacturer",
                    is_estimate=False,
                )
                for key, value in (
                    ("kcal", "1"),
                    ("protein", "0"),
                    ("carbs", "2"),
                    ("fat", "3"),
                )
            ],
        )
        session.add(item)
        session.flush()
        item_id = item.id
        before = {
            row.nutrient: (
                row.value,
                row.source_url,
                row.source_consulted_on,
                row.source_category,
                row.is_estimate,
            )
            for row in item.nutrients
        }
    with SessionLocal.begin() as session:
        update_foodstuff(
            session, item_id, FoodstuffUpdate(unit=unit), owner_id=owner.id
        )
    with SessionLocal() as session:
        item = session.get_one(Foodstuff, item_id)
        assert item.unit == unit
        result = nutrition_per_serving(
            [ResolvedNutritionIngredient(Decimal(amount), item)], 1
        )
        assert result.kcal.status == "exact"
        assert result.kcal.value == Decimal(expected)
        assert {
            row.nutrient: (
                row.value,
                row.source_url,
                row.source_consulted_on,
                row.source_category,
                row.is_estimate,
            )
            for row in item.nutrients
        } == before


def test_recipe_list_batches_nutrients_across_disjoint_recipes(
    client: object, signed_in_user: UserOut
) -> None:
    from fastapi.testclient import TestClient
    from sqlalchemy import event

    from app.infrastructure.database.session import engine
    from tests.foodstuffs.helpers import create_foodstuff
    from tests.recipes.helpers import create_recipe

    assert isinstance(client, TestClient)
    for index in range(3):
        food = create_foodstuff(
            client, name=f"List food {index}", kcal=100 + index, protein=0, fiber=None
        )
        create_recipe(client, f"List recipe {index}", food["id"])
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
        response = client.get("/recipes")
        assert response.status_code == HTTPStatus.OK
        bodies = response.json()
        assert len(bodies) == 3
        assert {body["name"]: body["kcal"] for body in bodies} == {
            f"List recipe {index}": {"status": "exact", "value": (100 + index) / 2}
            for index in range(3)
        }
        assert all(
            body["protein"] == {"status": "exact", "value": 0}
            and body["fiber"] == {"status": "unknown", "value": None}
            for body in bodies
        )
        assert 0 < len(statements) <= 2
    finally:
        event.remove(engine, "before_cursor_execute", record)

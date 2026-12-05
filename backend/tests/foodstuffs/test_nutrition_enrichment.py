from collections.abc import Callable
from decimal import Decimal

import pytest

from app.core.exceptions import ConflictError
from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.schemas.nutrition_enrichment import (
    FoodstuffNutritionSnapshot,
    NutritionFill,
)
from app.foodstuffs.services.foodstuffs import fill_foodstuff_nutrition
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal


def test_enrichment_identity_preserves_exact_snapshot() -> None:
    name = " Oats "
    brand = " "
    details = " raw "

    snapshot = FoodstuffNutritionSnapshot(
        name=name, brand=brand, details=details, unit=Unit.G
    )

    assert (snapshot.name, snapshot.brand, snapshot.details) == (name, brand, details)


def test_fill_missing_nutrition_only_changes_unknown_supplied_values() -> None:
    foodstuff = Foodstuff(
        name="Oats",
        unit=Unit.G,
        protein=Decimal(0),
        carbs=Decimal(60),
        fiber=Decimal(10),
    )

    applied, retained = foodstuff.fill_missing_nutrition(
        [
            ("fat", Decimal(7)),
            ("protein", Decimal(13)),
            ("kcal", Decimal(370)),
            ("carbs", Decimal(65)),
        ]
    )

    assert applied == ["fat", "kcal"]
    assert retained == ["protein", "carbs"]
    assert foodstuff.fat == Decimal(7)
    assert foodstuff.kcal == Decimal(370)
    assert foodstuff.protein == Decimal(0)
    assert foodstuff.carbs == Decimal(60)
    assert foodstuff.fiber == Decimal(10)


def test_fill_foodstuff_nutrition_reports_and_persists_update(
    provider_user: Callable[[str], UserOut],
) -> None:
    owner = provider_user("Catalogue owner")
    with SessionLocal.begin() as session:
        foodstuff = Foodstuff(
            name="Oats", unit=Unit.G, owner_id=owner.id, protein=Decimal(0)
        )
        session.add(foodstuff)
        session.flush()
        foodstuff_id = foodstuff.id

    with SessionLocal.begin() as session:
        result = fill_foodstuff_nutrition(
            session,
            foodstuff_id,
            FoodstuffNutritionSnapshot(
                name="Oats", brand=None, details=None, unit=Unit.G
            ),
            NutritionFill(kcal=Decimal(370), protein=Decimal(13)),
            owner_id=owner.id,
        )

    assert result.applied == ["kcal"]
    assert result.retained == ["protein"]
    assert result.foodstuff.kcal == Decimal(370)
    assert result.foodstuff.protein == Decimal(0)
    with SessionLocal() as session:
        saved = session.get(Foodstuff, foodstuff_id)
        assert saved is not None
        assert saved.kcal == result.foodstuff.kcal
        assert saved.protein == result.foodstuff.protein


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "Wheat"),
        ("brand", "Another brand"),
        ("details", "Raw"),
        ("unit", Unit.ML),
    ],
)
def test_fill_foodstuff_nutrition_rejects_stale_snapshot(
    provider_user: Callable[[str], UserOut], field: str, value: str | Unit
) -> None:
    owner = provider_user("Catalogue owner")
    with SessionLocal.begin() as session:
        foodstuff = Foodstuff(
            name="Oats", brand="Mill", details="Cooked", unit=Unit.G, owner_id=owner.id
        )
        session.add(foodstuff)
        session.flush()
        foodstuff_id = foodstuff.id

    expected = FoodstuffNutritionSnapshot(
        name="Oats", brand="Mill", details="Cooked", unit=Unit.G
    ).model_copy(update={field: value})
    with pytest.raises(ConflictError), SessionLocal.begin() as session:
        fill_foodstuff_nutrition(
            session,
            foodstuff_id,
            expected,
            NutritionFill(kcal=Decimal(370)),
            owner_id=owner.id,
        )

    with SessionLocal() as session:
        saved = session.get(Foodstuff, foodstuff_id)
        assert saved is not None
        assert saved.kcal is None

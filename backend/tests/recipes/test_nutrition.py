from dataclasses import dataclass
from decimal import Decimal as D

from app.foodstuffs.models.unit import Unit
from app.recipes.services.nutrition import (
    NutrientResult,
    ResolvedNutritionIngredient,
    nutrition_per_serving,
)


@dataclass
class Food:
    unit: Unit
    kcal: D | None
    carbs: D | None
    protein: D | None
    fat: D | None
    fiber: D | None


def test_fractional_mixed_units_are_calculated_before_division() -> None:
    ingredients = [
        ResolvedNutritionIngredient(
            D("12.5"), Food(Unit.G, D(100), D(10), D(20), D(30), D(40))
        ),
        ResolvedNutritionIngredient(
            D("25.5"), Food(Unit.ML, D(200), D(20), D(40), D(60), D(80))
        ),
        ResolvedNutritionIngredient(
            D("1.5"), Food(Unit.PIECE, D(2), D("0.2"), D("0.4"), D("0.6"), D("0.8"))
        ),
    ]
    summary = nutrition_per_serving(ingredients, 3)
    assert summary.kcal == NutrientResult("exact", D("22.16666666666666666666666667"))
    assert summary.carbs == NutrientResult("exact", D("2.216666666666666666666666667"))
    assert summary.protein == NutrientResult(
        "exact", D("4.433333333333333333333333333")
    )
    assert summary.fat == NutrientResult("exact", D("6.65"))
    assert summary.fiber == NutrientResult("exact", D("8.866666666666666666666666667"))


def test_completeness_is_independent_for_each_nutrient() -> None:
    ingredients = [
        ResolvedNutritionIngredient(D(100), Food(Unit.G, D(0), D(0), None, D(5), None)),
        ResolvedNutritionIngredient(D(100), Food(Unit.G, D(0), None, None, D(7), D(0))),
    ]
    summary = nutrition_per_serving(ingredients, 2)
    assert summary.kcal == NutrientResult("exact", D(0))
    assert summary.carbs == NutrientResult("minimum", D(0))
    assert summary.protein == NutrientResult("unknown", None)
    assert summary.fat == NutrientResult("exact", D(6))
    assert summary.fiber == NutrientResult("minimum", D(0))
    empty = nutrition_per_serving([], 2)
    for result in (empty.kcal, empty.carbs, empty.protein, empty.fat, empty.fiber):
        assert result == NutrientResult("unknown", None)

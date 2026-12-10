from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, Protocol, assert_never

from app.core.nutrition import NutritionField
from app.foodstuffs.models.unit import Unit


class NutritionFoodstuff(Protocol):
    @property
    def unit(self) -> Unit: ...
    @property
    def kcal(self) -> Decimal | None: ...
    @property
    def carbs(self) -> Decimal | None: ...
    @property
    def protein(self) -> Decimal | None: ...
    @property
    def fat(self) -> Decimal | None: ...
    @property
    def fiber(self) -> Decimal | None: ...


class NutritionIngredient(Protocol):
    @property
    def amount(self) -> Decimal: ...
    @property
    def foodstuff(self) -> NutritionFoodstuff: ...


@dataclass(frozen=True)
class ResolvedNutritionIngredient:
    amount: Decimal
    foodstuff: NutritionFoodstuff


@dataclass(frozen=True)
class NutrientResult:
    status: Literal["exact", "minimum", "unknown"]
    value: Decimal | None


@dataclass(frozen=True)
class NutritionSummary:
    kcal: NutrientResult
    carbs: NutrientResult
    protein: NutrientResult
    fat: NutrientResult
    fiber: NutrientResult


def nutrition_per_serving(
    ingredients: Sequence[NutritionIngredient], servings: int
) -> NutritionSummary:
    def calculate(attribute: NutritionField) -> NutrientResult:
        total = Decimal(0)
        known = 0
        for ingredient in ingredients:
            value = _nutrition_value(ingredient.foodstuff, attribute)
            if value is None:
                continue
            known += 1
            factor = (
                Decimal(100)
                if ingredient.foodstuff.unit in (Unit.G, Unit.ML)
                else Decimal(1)
            )
            total += ingredient.amount * value / factor
        if known == 0:
            return NutrientResult(status="unknown", value=None)
        return NutrientResult(
            status="exact" if known == len(ingredients) else "minimum",
            value=total / Decimal(servings),
        )

    return NutritionSummary(
        kcal=calculate("kcal"),
        carbs=calculate("carbs"),
        protein=calculate("protein"),
        fat=calculate("fat"),
        fiber=calculate("fiber"),
    )


def _nutrition_value(
    foodstuff: NutritionFoodstuff, attribute: NutritionField
) -> Decimal | None:
    match attribute:
        case "kcal":
            return foodstuff.kcal
        case "carbs":
            return foodstuff.carbs
        case "protein":
            return foodstuff.protein
        case "fat":
            return foodstuff.fat
        case "fiber":
            return foodstuff.fiber
        case _:
            assert_never(attribute)

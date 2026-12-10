from typing import TypedDict

from app.recipes.schemas.nutrition import (
    ExactNutrition,
    MinimumNutrition,
    UnknownNutrition,
)
from app.recipes.schemas.nutrition import (
    NutrientResult as ApiNutrientResult,
)
from app.recipes.services.nutrition import NutrientResult, NutritionSummary


class NutritionFields(TypedDict):
    kcal: ApiNutrientResult
    carbs: ApiNutrientResult
    protein: ApiNutrientResult
    fat: ApiNutrientResult
    fiber: ApiNutrientResult


def nutrition_fields(summary: NutritionSummary) -> NutritionFields:
    return {
        "kcal": _nutrient_out(summary.kcal),
        "carbs": _nutrient_out(summary.carbs),
        "protein": _nutrient_out(summary.protein),
        "fat": _nutrient_out(summary.fat),
        "fiber": _nutrient_out(summary.fiber),
    }


def _nutrient_out(result: NutrientResult) -> ApiNutrientResult:
    if result.status == "unknown":
        return UnknownNutrition(status="unknown", value=None)
    if result.value is None:
        raise ValueError("Known nutrient results must have a value")
    if result.status == "minimum":
        return MinimumNutrition(status="minimum", value=result.value)
    return ExactNutrition(status="exact", value=result.value)

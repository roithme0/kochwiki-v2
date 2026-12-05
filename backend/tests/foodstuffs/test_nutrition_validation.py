from decimal import Decimal

import pytest
from pydantic import BaseModel, ValidationError

from app.foodstuffs.schemas.foodstuff import FoodstuffCreate, FoodstuffUpdate
from app.foodstuffs.schemas.nutrition_enrichment import NutritionFill


@pytest.mark.parametrize("schema", [FoodstuffCreate, FoodstuffUpdate, NutritionFill])
@pytest.mark.parametrize("field", ["kcal", "carbs", "protein", "fat", "fiber"])
@pytest.mark.parametrize("value", ["0", "99999999.9999"])
def test_nutrition_accepts_database_precision(
    schema: type[BaseModel], field: str, value: str
) -> None:
    payload: dict[str, object] = {field: value}
    if schema is FoodstuffCreate:
        payload.update(name="Oats", unit="G")
    result = schema.model_validate(payload)
    assert getattr(result, field) == Decimal(value)


@pytest.mark.parametrize("schema", [FoodstuffCreate, FoodstuffUpdate, NutritionFill])
@pytest.mark.parametrize("field", ["kcal", "carbs", "protein", "fat", "fiber"])
@pytest.mark.parametrize("value", ["100000000", "0.00001", "-1", "NaN"])
def test_nutrition_rejects_values_outside_database_precision(
    schema: type[BaseModel], field: str, value: str
) -> None:
    payload: dict[str, object] = {field: value}
    if schema is FoodstuffCreate:
        payload.update(name="Oats", unit="G")
    with pytest.raises(ValidationError):
        schema.model_validate(payload)

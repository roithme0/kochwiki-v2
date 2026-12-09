from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.json_schema import SkipJsonSchema

from app.core.nutrition import NutritionField
from app.foodstuffs.config import (
    BRAND_MAX_LENGTH,
    DETAILS_MAX_LENGTH,
    NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
)
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.schemas.foodstuff import FoodstuffOut
from app.foodstuffs.schemas.nutrition import NutrientValue


def nutrition_fill_schema(schema: dict[str, object]) -> None:
    schema["minProperties"] = 1
    properties = schema.get("properties")
    if isinstance(properties, dict):
        for field in properties.values():
            if isinstance(field, dict):
                field.pop("default", None)


class FoodstuffNutritionSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=NAME_MIN_LENGTH, max_length=NAME_MAX_LENGTH)
    brand: str | None = Field(max_length=BRAND_MAX_LENGTH)
    details: str | None = Field(max_length=DETAILS_MAX_LENGTH)
    unit: Unit


class NutritionFill(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, json_schema_extra=nutrition_fill_schema
    )

    kcal: NutrientValue | SkipJsonSchema[None] = None
    carbs: NutrientValue | SkipJsonSchema[None] = None
    protein: NutrientValue | SkipJsonSchema[None] = None
    fat: NutrientValue | SkipJsonSchema[None] = None
    fiber: NutrientValue | SkipJsonSchema[None] = None

    @model_validator(mode="after")
    def require_values(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("Supply at least one nutritional value")
        if any(value is None for value in self.model_dump(exclude_unset=True).values()):
            raise ValueError("Nutritional values cannot be null")
        return self

    def supplied_values(self) -> list[tuple[NutritionField, Decimal]]:
        values: tuple[tuple[NutritionField, Decimal | None], ...] = (
            ("kcal", self.kcal),
            ("carbs", self.carbs),
            ("protein", self.protein),
            ("fat", self.fat),
            ("fiber", self.fiber),
        )
        return [(name, value) for name, value in values if value is not None]


class NutritionFillResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    foodstuff: FoodstuffOut
    applied: list[NutritionField]
    retained: list[NutritionField]

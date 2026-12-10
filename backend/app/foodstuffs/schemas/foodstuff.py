from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.schemas.common import reject_nul_characters
from app.core.schemas.nutrition import NutrientJsonValue
from app.foodstuffs.config import (
    BRAND_MAX_LENGTH,
    DETAILS_MAX_LENGTH,
    NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
)
from app.foodstuffs.models.category import FoodstuffCategory
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.normalization import (
    normalize_foodstuff_name,
    normalize_foodstuff_optional_text,
)
from app.foodstuffs.schemas.nutrition import NutrientValue


class FoodstuffSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid", strict=True)

    id: int = Field(gt=0)
    imageId: UUID | None
    name: str
    brand: str | None
    details: str | None
    unit: Unit = Field(strict=False)
    unitVerbose: str
    category: FoodstuffCategory | None = Field(strict=False)
    kcal: NutrientJsonValue | None
    carbs: NutrientJsonValue | None
    protein: NutrientJsonValue | None
    fat: NutrientJsonValue | None
    fiber: NutrientJsonValue | None

    @field_validator("unit", mode="before")
    @classmethod
    def validate_unit_string(cls, value: object) -> str:
        if isinstance(value, str):
            return value
        raise ValueError("unit must be a string")


class FoodstuffFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=NAME_MIN_LENGTH, max_length=NAME_MAX_LENGTH)
    brand: str | None = Field(default=None, max_length=BRAND_MAX_LENGTH)
    details: str | None = Field(default=None, max_length=DETAILS_MAX_LENGTH)
    unit: Unit
    category: FoodstuffCategory | None = None
    kcal: NutrientValue | None = None
    carbs: NutrientValue | None = None
    protein: NutrientValue | None = None
    fat: NutrientValue | None = None
    fiber: NutrientValue | None = None

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value: object) -> object:
        value = reject_nul_characters(value)
        return normalize_foodstuff_name(value) if isinstance(value, str) else value

    @field_validator("brand", "details", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        value = reject_nul_characters(value)
        return (
            normalize_foodstuff_optional_text(value)
            if isinstance(value, str)
            else value
        )


class FoodstuffCreate(FoodstuffFields):
    imageId: UUID | None = None


class FoodstuffUpdate(FoodstuffFields):
    imageId: UUID | None = None
    name: str | None = Field(
        default=None, min_length=NAME_MIN_LENGTH, max_length=NAME_MAX_LENGTH
    )
    brand: str | None = Field(default=None, max_length=BRAND_MAX_LENGTH)
    unit: Unit | None = None

    @model_validator(mode="after")
    def validate_required_fields(self) -> Self:
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name cannot be null")
        if "unit" in self.model_fields_set and self.unit is None:
            raise ValueError("unit cannot be null")
        return self


class FoodstuffOut(FoodstuffSummaryOut):
    recipeVersionIds: list[UUID]


class FoodstuffDetailOut(FoodstuffOut):
    isOwner: bool

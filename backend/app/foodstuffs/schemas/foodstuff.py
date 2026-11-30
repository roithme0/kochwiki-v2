from decimal import Decimal
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.schemas.common import NonnegativeJsonDecimal
from app.foodstuffs.models.unit import Unit


class FoodstuffSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid", strict=True)

    id: int = Field(gt=0)
    imageId: UUID | None
    name: str
    brand: str | None
    details: str | None
    unit: Unit = Field(strict=False)
    unitVerbose: str
    kcal: NonnegativeJsonDecimal | None
    carbs: NonnegativeJsonDecimal | None
    protein: NonnegativeJsonDecimal | None
    fat: NonnegativeJsonDecimal | None
    fiber: NonnegativeJsonDecimal | None

    @field_validator("unit", mode="before")
    @classmethod
    def validate_unit_string(cls, value: object) -> str:
        if isinstance(value, str):
            return value
        raise ValueError("unit must be a string")


class FoodstuffFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=50)
    brand: str | None = Field(default=None, max_length=100)
    details: str | None = Field(default=None, max_length=250)
    unit: Unit
    kcal: Decimal | None = Field(default=None, ge=0)
    carbs: Decimal | None = Field(default=None, ge=0)
    protein: Decimal | None = Field(default=None, ge=0)
    fat: Decimal | None = Field(default=None, ge=0)
    fiber: Decimal | None = Field(default=None, ge=0)

    @field_validator("details", mode="before")
    @classmethod
    def normalize_details(cls, value: object) -> object:
        return value.strip() or None if isinstance(value, str) else value

    @field_validator("brand", mode="before")
    @classmethod
    def empty_brand_is_none(cls, value: object) -> object:
        return None if value == "" else value


class FoodstuffCreate(FoodstuffFields):
    imageId: UUID | None = None


class FoodstuffUpdate(FoodstuffFields):
    imageId: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=50)
    brand: str | None = Field(default=None, max_length=100)
    unit: Unit | None = None
    kcal: Decimal | None = Field(default=None, ge=0)
    carbs: Decimal | None = Field(default=None, ge=0)
    protein: Decimal | None = Field(default=None, ge=0)
    fat: Decimal | None = Field(default=None, ge=0)
    fiber: Decimal | None = Field(default=None, ge=0)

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

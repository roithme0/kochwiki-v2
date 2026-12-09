from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.schemas.common import JsonDecimal, JsonDecimalOf, reject_nul_characters
from app.foodstuffs.schemas.foodstuff import FoodstuffSummaryOut
from app.recipes.config import (
    INGREDIENT_AMOUNT_EXCLUSIVE_MIN,
    INGREDIENT_AMOUNT_PRECISION,
    INGREDIENT_AMOUNT_SCALE,
    MAX_INGREDIENT_AMOUNT,
    MAX_INGREDIENT_INDEX,
    MAX_NAME_LENGTH,
    MAX_PREPTIME_MINUTES,
    MAX_SERVINGS,
    MAX_STEP_DESCRIPTION_LENGTH,
    MAX_STEP_INDEX,
    MIN_INGREDIENT_INDEX,
    MIN_NAME_LENGTH,
    MIN_PREPTIME_MINUTES,
    MIN_SERVINGS,
    MIN_STEP_DESCRIPTION_LENGTH,
    MIN_STEP_INDEX,
)
from app.recipes.models.version_state import RecipeVersionState
from app.recipes.schemas.nutrition import NutrientResult

IngredientAmountOutput = JsonDecimalOf[
    Annotated[Decimal, Field(gt=INGREDIENT_AMOUNT_EXCLUSIVE_MIN)]
]
IngredientAmount = JsonDecimalOf[
    Annotated[
        Decimal,
        Field(
            gt=INGREDIENT_AMOUNT_EXCLUSIVE_MIN,
            le=MAX_INGREDIENT_AMOUNT,
            max_digits=INGREDIENT_AMOUNT_PRECISION,
            decimal_places=INGREDIENT_AMOUNT_SCALE,
        ),
    ]
]


class IngredientWrite(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    index: int = Field(ge=MIN_INGREDIENT_INDEX, le=MAX_INGREDIENT_INDEX)
    amount: IngredientAmount
    foodstuffId: int = Field(gt=0)


class StepWrite(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    index: int = Field(ge=MIN_STEP_INDEX, le=MAX_STEP_INDEX)
    description: str = Field(
        min_length=MIN_STEP_DESCRIPTION_LENGTH, max_length=MAX_STEP_DESCRIPTION_LENGTH
    )

    @field_validator("description", mode="before")
    @classmethod
    def trim_description(cls, value: object) -> object:
        value = reject_nul_characters(value)
        return value.strip() if isinstance(value, str) else value


class RecipePresentationIngredientResolve(IngredientWrite):
    model_config = ConfigDict(extra="forbid", strict=True)


class RecipePresentationStepResolve(StepWrite):
    model_config = ConfigDict(extra="forbid", strict=True)


class RecipePresentationResolve(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    servings: int = Field(ge=MIN_SERVINGS, le=MAX_SERVINGS)
    preptime: int | None = Field(ge=MIN_PREPTIME_MINUTES, le=MAX_PREPTIME_MINUTES)
    ingredients: list[RecipePresentationIngredientResolve]
    steps: list[RecipePresentationStepResolve]

    @field_validator("ingredients")
    @classmethod
    def validate_unique_ingredients(
        cls, value: list[RecipePresentationIngredientResolve]
    ) -> list[RecipePresentationIngredientResolve]:
        _validate_unique_indexes(
            [ingredient.index for ingredient in value], "ingredient"
        )
        if len({ingredient.foodstuffId for ingredient in value}) != len(value):
            raise ValueError("foodstuffs must be unique per recipe")
        return value

    @field_validator("steps")
    @classmethod
    def validate_unique_step_indexes(
        cls, value: list[RecipePresentationStepResolve]
    ) -> list[RecipePresentationStepResolve]:
        _validate_unique_indexes([step.index for step in value], "step")
        return value


class RecipePresentationIngredientOut(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    index: int = Field(ge=MIN_INGREDIENT_INDEX)
    amount: IngredientAmountOutput
    foodstuff: FoodstuffSummaryOut


class RecipePresentationStepOut(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    index: int = Field(ge=MIN_STEP_INDEX)
    description: str = Field(
        min_length=MIN_STEP_DESCRIPTION_LENGTH, max_length=MAX_STEP_DESCRIPTION_LENGTH
    )


class RecipePresentationOut(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    servings: int = Field(ge=MIN_SERVINGS)
    preptime: int | None = Field(ge=MIN_PREPTIME_MINUTES)
    kcal: NutrientResult
    carbs: NutrientResult
    protein: NutrientResult
    fat: NutrientResult
    fiber: NutrientResult
    ingredients: list[RecipePresentationIngredientOut]
    steps: list[RecipePresentationStepOut]


def _validate_unique_indexes(indexes: list[int], item_name: str) -> None:
    if len(indexes) != len(set(indexes)):
        raise ValueError(f"{item_name} indexes must be unique per recipe")


class RecipeVersionFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=MIN_NAME_LENGTH, max_length=MAX_NAME_LENGTH)
    servings: int = Field(ge=MIN_SERVINGS, le=MAX_SERVINGS)
    preptime: int | None = Field(
        default=None, ge=MIN_PREPTIME_MINUTES, le=MAX_PREPTIME_MINUTES
    )

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value: object) -> object:
        value = reject_nul_characters(value)
        return value.strip() if isinstance(value, str) else value


class RecipeVersionWrite(RecipeVersionFields):
    imageId: UUID | None = Field(
        default=None,
        description="Omit to keep or inherit the source image; null removes it; an ID selects a validated image.",
    )
    ingredients: list[IngredientWrite] = Field(
        default_factory=list, max_length=MAX_INGREDIENT_INDEX - MIN_INGREDIENT_INDEX + 1
    )
    steps: list[StepWrite] = Field(
        default_factory=list, max_length=MAX_STEP_INDEX - MIN_STEP_INDEX + 1
    )

    @field_validator("ingredients")
    @classmethod
    def validate_unique_ingredients(
        cls, value: list[IngredientWrite]
    ) -> list[IngredientWrite]:
        _validate_unique_indexes(
            [ingredient.index for ingredient in value], "ingredient"
        )
        if len({ingredient.foodstuffId for ingredient in value}) != len(value):
            raise ValueError("foodstuffs must be unique per recipe")
        return value

    @field_validator("steps")
    @classmethod
    def validate_unique_step_indexes(cls, value: list[StepWrite]) -> list[StepWrite]:
        _validate_unique_indexes([step.index for step in value], "step")
        return value


class IngredientOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int
    index: int
    amount: JsonDecimal
    foodstuff: FoodstuffSummaryOut
    recipeVersionId: UUID


class StepOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int
    index: int
    description: str
    recipeVersionId: UUID


class RecipeImageDimensionsOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    width: int = Field(gt=0)
    height: int = Field(gt=0)


class RecipeVersionOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recipeLineageId: UUID
    recipeVersionId: UUID
    ownerId: int = Field(gt=0)
    imageId: UUID | None
    imageDimensions: RecipeImageDimensionsOut | None
    state: RecipeVersionState
    createdAt: datetime
    lastModified: datetime
    name: str
    servings: int
    preptime: int | None
    kcal: NutrientResult
    carbs: NutrientResult
    protein: NutrientResult
    fat: NutrientResult
    fiber: NutrientResult
    ingredients: list[IngredientOut]
    steps: list[StepOut]


class RecipeLineageOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recipeLineageId: UUID
    ownerId: int = Field(gt=0)
    versions: list[RecipeVersionOut]

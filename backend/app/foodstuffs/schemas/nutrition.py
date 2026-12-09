from decimal import Decimal
from typing import Annotated

from pydantic import Field

from app.core.nutrition import MIN_NUTRITION_VALUE
from app.foodstuffs.config import (
    NUTRITION_PRECISION,
    NUTRITION_SCALE,
)


def _nutrient_schema(schema: dict[str, object]) -> None:
    branches = schema.get("anyOf")
    if not isinstance(branches, list):
        return
    for branch in branches:
        if isinstance(branch, dict) and branch.get("type") == "number":
            quantum = Decimal(1).scaleb(-NUTRITION_SCALE)
            branch["maximum"] = float(
                Decimal(10) ** (NUTRITION_PRECISION - NUTRITION_SCALE) - quantum
            )
            branch["multipleOf"] = float(quantum)
            return
    raise TypeError("Expected nutrition number branch")


NutrientValue = Annotated[
    Decimal,
    Field(
        ge=MIN_NUTRITION_VALUE,
        max_digits=NUTRITION_PRECISION,
        decimal_places=NUTRITION_SCALE,
        allow_inf_nan=False,
        json_schema_extra=_nutrient_schema,
    ),
]

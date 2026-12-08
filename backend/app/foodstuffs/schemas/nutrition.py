from decimal import Decimal
from typing import Annotated

from pydantic import Field

from app.core.nutrition import MIN_NUTRITION_VALUE
from app.foodstuffs.config import (
    NUTRITION_PRECISION,
    NUTRITION_SCALE,
)

NutrientValue = Annotated[
    Decimal,
    Field(
        ge=MIN_NUTRITION_VALUE,
        max_digits=NUTRITION_PRECISION,
        decimal_places=NUTRITION_SCALE,
        allow_inf_nan=False,
    ),
]

from decimal import Decimal
from typing import Annotated

from pydantic import Field

from app.core.nutrition import MIN_NUTRITION_VALUE
from app.core.schemas.common import JsonDecimalOf

NutrientJsonValue = JsonDecimalOf[Annotated[Decimal, Field(ge=MIN_NUTRITION_VALUE)]]

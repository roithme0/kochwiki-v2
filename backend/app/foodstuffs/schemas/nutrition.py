from decimal import Decimal
from typing import Annotated

from pydantic import Field

NutrientValue = Annotated[
    Decimal, Field(ge=0, max_digits=12, decimal_places=4, allow_inf_nan=False)
]

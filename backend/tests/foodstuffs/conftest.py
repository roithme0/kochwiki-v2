from datetime import date
from decimal import Decimal

import pytest

from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.models.unit import Unit
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal


@pytest.fixture
def cited_food(signed_in_user: UserOut) -> dict[str, int | str | None]:
    with SessionLocal.begin() as session:
        item = Foodstuff(
            name="Oats",
            owner_id=signed_in_user.id,
            unit=Unit.G,
            kcal=Decimal("1.2345"),
            carbs=Decimal(60),
            protein=Decimal(0),
            fat=Decimal(7),
        )
        session.add(item)
        session.flush()
        row = next(row for row in item.nutrients if row.nutrient == "kcal")
        row.source_url = "https://example.test/label"
        row.source_consulted_on = date(2024, 1, 1)
        row.source_category = "manufacturer"
        row.is_estimate = False
        return {
            "id": item.id,
            "name": item.name,
            "brand": item.brand,
            "details": item.details,
            "unit": item.unit.value,
        }

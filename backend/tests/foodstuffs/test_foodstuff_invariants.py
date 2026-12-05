from collections.abc import Callable
from decimal import Decimal

import pytest
from pydantic import BaseModel, ValidationError

from app.core.exceptions import ConflictError
from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.schemas.foodstuff import FoodstuffCreate, FoodstuffUpdate
from app.foodstuffs.schemas.nutrition_enrichment import NutritionFill
from app.foodstuffs.services.foodstuffs import create_foodstuff, update_foodstuff
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal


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


@pytest.mark.parametrize("brand", [None, "Mill"])
def test_create_rejects_duplicate_name_and_brand(
    provider_user: Callable[[str], UserOut], brand: str | None
) -> None:
    owner = provider_user("Owner")
    with SessionLocal.begin() as session:
        session.add(Foodstuff(name="Oats", brand=brand, unit=Unit.G, owner_id=owner.id))

    with pytest.raises(ConflictError), SessionLocal.begin() as session:
        create_foodstuff(
            session,
            FoodstuffCreate(name="Oats", brand=brand, unit=Unit.G),
            owner_id=owner.id,
        )


def test_update_rejects_duplicate_unbranded_foodstuff(
    provider_user: Callable[[str], UserOut],
) -> None:
    owner = provider_user("Owner")
    with SessionLocal.begin() as session:
        session.add(Foodstuff(name="Oats", unit=Unit.G, owner_id=owner.id))
        other = Foodstuff(name="Rice", unit=Unit.G, owner_id=owner.id)
        session.add(other)
        session.flush()
        other_id = other.id

    with pytest.raises(ConflictError), SessionLocal.begin() as session:
        update_foodstuff(
            session, other_id, FoodstuffUpdate(name="Oats"), owner_id=owner.id
        )


def test_same_name_is_allowed_for_different_brand_or_owner(
    provider_user: Callable[[str], UserOut],
) -> None:
    owner = provider_user("Owner")
    other_owner = provider_user("Other owner")
    with SessionLocal.begin() as session:
        session.add_all(
            [
                Foodstuff(name="Oats", unit=Unit.G, owner_id=owner.id),
                Foodstuff(name="Oats", brand="Mill", unit=Unit.G, owner_id=owner.id),
                Foodstuff(name="Oats", unit=Unit.G, owner_id=other_owner.id),
            ]
        )
        session.flush()

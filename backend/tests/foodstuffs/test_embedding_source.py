from collections.abc import Callable
from decimal import Decimal
from unittest.mock import Mock

import pytest
from sqlalchemy import select

from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.models.unit import Unit
from app.foodstuffs.schemas.foodstuff import FoodstuffUpdate
from app.foodstuffs.services import foodstuffs
from app.foodstuffs.services.embeddings import source_text, source_text_sql_expression
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal


@pytest.mark.parametrize(
    ("brand", "details", "expected"),
    [
        (None, None, "Oats"),
        ("", "", "Oats"),
        ("Miller", None, "Oats\nBrand: Miller"),
        (None, "Rolled", "Oats\nDetails: Rolled"),
        ("Miller", "Rolled", "Oats\nBrand: Miller\nDetails: Rolled"),
    ],
    ids=["null", "legacy-empty", "brand", "details", "both"],
)
def test_source_text_matches_database_expression(
    provider_user: Callable[[str], UserOut],
    brand: str | None,
    details: str | None,
    expected: str,
) -> None:
    owner = provider_user("Catalogue owner")
    with SessionLocal.begin() as session:
        foodstuff = Foodstuff(
            name="Oats", brand=brand, details=details, unit=Unit.G, owner_id=owner.id
        )
        session.add(foodstuff)
        session.flush()
        sql_text = session.scalar(
            select(source_text_sql_expression()).where(Foodstuff.id == foodstuff.id)
        )
        assert source_text(foodstuff) == expected
        assert sql_text == expected


@pytest.mark.parametrize(
    ("changes", "refresh_expected"),
    [
        (FoodstuffUpdate(name="Barley"), True),
        (FoodstuffUpdate(brand="Miller"), True),
        (FoodstuffUpdate(details="Rolled"), True),
        (FoodstuffUpdate(kcal=Decimal(370)), False),
        (FoodstuffUpdate(name="Oats"), False),
        (FoodstuffUpdate(brand="", details=""), False),
    ],
    ids=["name", "brand", "details", "nutrition", "unchanged", "empty"],
)
def test_update_marks_refresh_only_when_source_text_changes(
    provider_user: Callable[[str], UserOut],
    monkeypatch: pytest.MonkeyPatch,
    changes: FoodstuffUpdate,
    refresh_expected: bool,
) -> None:
    owner = provider_user("Catalogue owner")
    mark_refresh = Mock()
    monkeypatch.setattr(foodstuffs, "mark_foodstuff_refresh", mark_refresh)
    with SessionLocal.begin() as session:
        foodstuff = Foodstuff(name="Oats", unit=Unit.G, owner_id=owner.id)
        session.add(foodstuff)
        session.flush()

        foodstuffs.update_foodstuff(session, foodstuff.id, changes, owner_id=owner.id)

        if refresh_expected:
            mark_refresh.assert_called_once_with(session, foodstuff.id)
        else:
            mark_refresh.assert_not_called()

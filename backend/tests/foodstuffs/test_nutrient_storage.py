from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError

from app.foodstuffs.models.foodstuff import Foodstuff
from app.foodstuffs.models.foodstuff_nutrient import FoodstuffNutrient
from app.foodstuffs.models.unit import Unit
from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import SessionLocal, engine


@pytest.fixture
def foodstuff_id(provider_user: Callable[[str], UserOut]) -> int:
    owner = provider_user("Owner")
    with SessionLocal.begin() as session:
        foodstuff = Foodstuff(name="Oats", unit=Unit.G, owner_id=owner.id)
        session.add(foodstuff)
        session.flush()
        return foodstuff.id


def test_nutrient_storage_round_trip(foodstuff_id: int) -> None:
    values = {
        "kcal": Decimal("99999999.9999"),
        "carbs": Decimal(0),
        "protein": Decimal("1.2345"),
        "fat": Decimal(2),
        "fiber": Decimal(3),
    }
    with SessionLocal.begin() as session:
        parent = session.get(Foodstuff, foodstuff_id)
        assert parent is not None
        parent.nutrients = [
            FoodstuffNutrient(nutrient=key, value=value)
            for key, value in values.items()
        ]
        other = Foodstuff(
            name="Other", unit=Unit.G, owner_id=parent.owner_id, kcal=Decimal(4)
        )
        session.add(other)
        session.flush()
        other_id = other.id
    with SessionLocal() as session:
        saved = session.get(Foodstuff, foodstuff_id)
        assert saved is not None
        assert {row.nutrient: row.value for row in saved.nutrients} == values
        sibling = session.get_one(Foodstuff, other_id)
        assert {row.nutrient: row.value for row in sibling.nutrients} == {
            "kcal": Decimal(4)
        }
    column = next(
        c
        for c in inspect(engine).get_columns("foodstuff_nutrient")
        if c["name"] == "value"
    )
    assert (column["type"].precision, column["type"].scale) == (12, 4)


def test_distinct_citations_coexist_on_one_foodstuff(foodstuff_id: int) -> None:
    expected = {
        "kcal": ("https://example.test/one", date(2024, 1, 1), "manufacturer", False),
        "carbs": ("https://example.test/two", date(2024, 2, 2), "retailer", True),
        "protein": (
            "https://example.test/three",
            date(2024, 3, 3),
            "third_party",
            False,
        ),
    }
    with SessionLocal.begin() as session:
        for nutrient, (url, consulted, category, estimate) in expected.items():
            session.add(
                FoodstuffNutrient(
                    foodstuff_id=foodstuff_id,
                    nutrient=nutrient,
                    value=Decimal(1),
                    source_url=url,
                    source_consulted_on=consulted,
                    source_category=category,
                    is_estimate=estimate,
                )
            )
        session.add(
            FoodstuffNutrient(
                foodstuff_id=foodstuff_id, nutrient="fat", value=Decimal(0)
            )
        )
    with SessionLocal() as session:
        item = session.get_one(Foodstuff, foodstuff_id)
        assert {
            row.nutrient: (
                row.source_url,
                row.source_consulted_on,
                row.source_category,
                row.is_estimate,
            )
            for row in item.nutrients
            if row.nutrient != "fat"
        } == expected
        uncited = next(row for row in item.nutrients if row.nutrient == "fat")
        assert (
            uncited.source_url,
            uncited.source_consulted_on,
            uncited.source_category,
            uncited.is_estimate,
        ) == (None, None, None, None)


@pytest.mark.parametrize(
    "overrides",
    [
        {"nutrient": "invalid"},
        {"foodstuff_id": -1},
        {"value": None},
        {"value": Decimal(-1)},
        {"value": Decimal(100000000)},
        {"value": Decimal("NaN")},
    ],
)
def test_database_rejects_invalid_nutrient(
    foodstuff_id: int, overrides: dict[str, object]
) -> None:
    row: dict[str, object] = {
        "foodstuff_id": foodstuff_id,
        "nutrient": "kcal",
        "value": Decimal(1),
    }
    row.update(overrides)
    with pytest.raises(DBAPIError), engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO foodstuff_nutrient (foodstuff_id, nutrient, value) VALUES (:foodstuff_id, :nutrient, :value)"
            ),
            row,
        )


def test_database_rejects_duplicate_nutrient(foodstuff_id: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO foodstuff_nutrient (foodstuff_id, nutrient, value) VALUES (:id, 'kcal', 1)"
            ),
            {"id": foodstuff_id},
        )
    with pytest.raises(DBAPIError), engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO foodstuff_nutrient (foodstuff_id, nutrient, value) VALUES (:id, 'kcal', 2)"
            ),
            {"id": foodstuff_id},
        )


@pytest.mark.parametrize("category", ["manufacturer", "retailer", "third_party"])
@pytest.mark.parametrize("estimate", [True, False])
def test_complete_citation_round_trip(
    foodstuff_id: int, category: str, estimate: bool
) -> None:
    url = "HTTPS://%65xample.test/label%2farchive"
    with SessionLocal.begin() as session:
        session.add(
            FoodstuffNutrient(
                foodstuff_id=foodstuff_id,
                nutrient="kcal",
                value=Decimal(1),
                source_url=url,
                source_consulted_on=date(2024, 2, 29),
                source_category=category,
                is_estimate=estimate,
            )
        )
    with SessionLocal() as session:
        saved = session.get(Foodstuff, foodstuff_id)
        assert saved is not None
        row = saved.nutrients[0]
        assert (
            row.source_url,
            row.source_consulted_on,
            row.source_category,
            row.is_estimate,
        ) == (url, date(2024, 2, 29), category, estimate)


@pytest.mark.parametrize(
    "field", ["source_url", "source_consulted_on", "source_category", "is_estimate"]
)
@pytest.mark.parametrize("lone", [True, False])
def test_database_rejects_partial_citation(
    foodstuff_id: int, field: str, lone: bool
) -> None:
    citation: dict[str, object] = {
        "source_url": "https://example.test",
        "source_consulted_on": date(2024, 1, 1),
        "source_category": "manufacturer",
        "is_estimate": False,
    }
    citation = {
        key: (value if (key == field) == lone else None)
        for key, value in citation.items()
    }
    with pytest.raises(DBAPIError), engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO foodstuff_nutrient (foodstuff_id, nutrient, value, source_url, source_consulted_on, source_category, is_estimate) VALUES (:id, 'kcal', 1, :source_url, :source_consulted_on, :source_category, :is_estimate)"
            ),
            {"id": foodstuff_id, **citation},
        )


def test_database_rejects_unsupported_category(foodstuff_id: int) -> None:
    with pytest.raises(DBAPIError), engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO foodstuff_nutrient (foodstuff_id, nutrient, value, source_url, source_consulted_on, source_category, is_estimate) VALUES (:id, 'kcal', 1, 'https://example.test', '2024-01-01', 'other', false)"
            ),
            {"id": foodstuff_id},
        )


@pytest.mark.parametrize(
    "url",
    [
        "http://example.test/a",
        "https://example.test",
        "HTTPS://%65xample.test/label%2farchive",
        "https://[fe80::1%25eth0]/",
    ],
)
def test_citation_url_accepts_and_preserves_input(url: str) -> None:
    assert FoodstuffNutrient(source_url=url).source_url == url


@pytest.mark.parametrize(
    "url",
    [
        "/relative",
        "https:///path",
        "ftp://example.test",
        "https://[bad]/",
        "https://user:secret@example.test/",
        "https://example.test:0/",
        "https://example.test:65536/",
        "https://example.test/a b",
        "https://example.test/\npath",
    ],
)
def test_citation_url_rejects_invalid_input(url: str) -> None:
    with pytest.raises(ValueError):
        FoodstuffNutrient(source_url=url)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("source_consulted_on", "2024-01-01"),
        ("source_consulted_on", datetime(2024, 1, 1)),
        ("source_category", "other"),
        ("is_estimate", 0),
        ("is_estimate", "false"),
    ],
)
def test_citation_fields_reject_invalid_values(field: str, value: object) -> None:
    with pytest.raises(ValueError):
        FoodstuffNutrient(**{field: value})

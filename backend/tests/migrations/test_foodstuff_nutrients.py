from collections.abc import Callable, Iterator
from decimal import Decimal
from types import ModuleType

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import Connection, inspect, text
from sqlalchemy.exc import DBAPIError

from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import engine
from tests.migrations.helpers import load_migration

NUTRIENTS = {"kcal", "carbs", "protein", "fat", "fiber"}


@pytest.fixture
def legacy_foodstuffs(
    provider_user: Callable[[str], UserOut],
) -> Iterator[tuple[Connection, ModuleType, int, int, int]]:
    owner = provider_user("Owner")
    migration = load_migration("20261223_35_foodstuff_nutrients.py")
    with engine.connect() as connection:
        outer = connection.begin()
        try:
            with Operations.context(MigrationContext.configure(connection)):
                migration.downgrade()
                first = connection.scalar(
                    text(
                        "INSERT INTO foodstuff (owner_id, name, unit, kcal, carbs, protein, fat, fiber) "
                        "VALUES (:owner, 'All', 'G', 99999999.9999, 0, 1.2345, 2, 3) RETURNING id"
                    ),
                    {"owner": owner.id},
                )
                mixed = connection.scalar(
                    text(
                        "INSERT INTO foodstuff (owner_id, name, unit, kcal, protein) "
                        "VALUES (:owner, 'Mixed', 'G', 'NaN'::numeric, 4) RETURNING id"
                    ),
                    {"owner": owner.id},
                )
                unknown = connection.scalar(
                    text(
                        "INSERT INTO foodstuff (owner_id, name, unit) VALUES (:owner, 'Unknown', 'G') RETURNING id"
                    ),
                    {"owner": owner.id},
                )
                assert first is not None and mixed is not None and unknown is not None
                yield connection, migration, first, mixed, unknown
        finally:
            outer.rollback()


def test_upgrade_rolls_back_for_invalid_legacy_nutrient(
    legacy_foodstuffs: tuple[Connection, ModuleType, int, int, int],
) -> None:
    connection, migration, first, mixed, _ = legacy_foodstuffs
    with pytest.raises(DBAPIError) as failure, connection.begin_nested():
        migration.upgrade()
    assert failure.value.orig.diag.constraint_name == "ck_foodstuff_nutrient_value"
    assert not inspect(connection).has_table("foodstuff_nutrient")
    assert (
        connection.scalar(
            text("SELECT kcal::text FROM foodstuff WHERE id=:id"),
            {"id": mixed},
        )
        == "NaN"
    )
    assert {
        column["name"] for column in inspect(connection).get_columns("foodstuff")
    } >= NUTRIENTS
    assert connection.execute(
        text("SELECT kcal, carbs, protein, fat, fiber FROM foodstuff WHERE id=:id"),
        {"id": first},
    ).one() == (
        Decimal("99999999.9999"),
        Decimal(0),
        Decimal("1.2345"),
        Decimal(2),
        Decimal(3),
    )
    assert connection.scalar(
        text("SELECT protein FROM foodstuff WHERE id=:id"), {"id": mixed}
    ) == Decimal(4)
    connection.execute(
        text("UPDATE foodstuff SET kcal=5.4321 WHERE id=:id"), {"id": mixed}
    )
    migration.upgrade()
    assert connection.execute(
        text(
            "SELECT foodstuff_id, nutrient, value FROM foodstuff_nutrient ORDER BY foodstuff_id, nutrient"
        )
    ).all() == sorted(
        [
            (first, "kcal", Decimal("99999999.9999")),
            (first, "carbs", Decimal(0)),
            (first, "protein", Decimal("1.2345")),
            (first, "fat", Decimal(2)),
            (first, "fiber", Decimal(3)),
            (mixed, "kcal", Decimal("5.4321")),
            (mixed, "protein", Decimal(4)),
        ]
    )


def test_nutrient_migration_backfill(
    legacy_foodstuffs: tuple[Connection, ModuleType, int, int, int],
) -> None:
    connection, migration, first, mixed, unknown = legacy_foodstuffs
    connection.execute(
        text("UPDATE foodstuff SET kcal=5.4321 WHERE id=:id"), {"id": mixed}
    )
    migration.upgrade()
    assert not (
        {column["name"] for column in inspect(connection).get_columns("foodstuff")}
        & NUTRIENTS
    )
    result = connection.execute(
        text(
            "SELECT foodstuff_id, nutrient, value, source_url, source_consulted_on, "
            "source_category, is_estimate FROM foodstuff_nutrient ORDER BY foodstuff_id, nutrient"
        )
    ).all()
    assert {(row.foodstuff_id, row.nutrient): row.value for row in result} == {
        (first, "kcal"): Decimal("99999999.9999"),
        (first, "carbs"): Decimal(0),
        (first, "protein"): Decimal("1.2345"),
        (first, "fat"): Decimal(2),
        (first, "fiber"): Decimal(3),
        (mixed, "kcal"): Decimal("5.4321"),
        (mixed, "protein"): Decimal(4),
    }
    assert all(row[3:] == (None, None, None, None) for row in result)
    assert not any(row.foodstuff_id == unknown for row in result)


def test_nutrient_migration_round_trip(
    legacy_foodstuffs: tuple[Connection, ModuleType, int, int, int],
) -> None:
    connection, migration, first, mixed, unknown = legacy_foodstuffs
    connection.execute(
        text(
            "UPDATE foodstuff SET kcal=NULL, carbs=NULL, protein=NULL, fat=NULL, fiber=NULL WHERE id IN (:first, :mixed)"
        ),
        {"first": first, "mixed": mixed},
    )
    migration.upgrade()
    connection.execute(
        text("DELETE FROM foodstuff_nutrient WHERE foodstuff_id IN (:first, :mixed)"),
        {"first": first, "mixed": mixed},
    )
    connection.execute(
        text(
            "INSERT INTO foodstuff_nutrient (foodstuff_id, nutrient, value) VALUES "
            "(:first, 'kcal', 99999999.9999), (:first, 'carbs', 0), "
            "(:first, 'protein', 1.2345), (:first, 'fat', 2), (:first, 'fiber', 3), "
            "(:mixed, 'kcal', 5.4321), (:mixed, 'protein', 4)"
        ),
        {"first": first, "mixed": mixed},
    )
    connection.execute(
        text(
            "UPDATE foodstuff_nutrient SET source_url='https://example.test', "
            "source_consulted_on='2024-01-01', source_category='retailer', is_estimate=false "
            "WHERE foodstuff_id=:id AND nutrient='kcal'"
        ),
        {"id": mixed},
    )
    connection.execute(
        text(
            "INSERT INTO foodstuff_nutrient (foodstuff_id, nutrient, value) VALUES (:id, 'fat', 6.7891)"
        ),
        {"id": mixed},
    )
    migration.downgrade()
    assert not inspect(connection).has_table("foodstuff_nutrient")
    assert connection.execute(
        text("SELECT kcal, carbs, protein, fat, fiber FROM foodstuff WHERE id=:id"),
        {"id": first},
    ).one() == (
        Decimal("99999999.9999"),
        Decimal(0),
        Decimal("1.2345"),
        Decimal(2),
        Decimal(3),
    )
    assert connection.execute(
        text("SELECT kcal, carbs, protein, fat, fiber FROM foodstuff WHERE id=:id"),
        {"id": unknown},
    ).one() == (None, None, None, None, None)
    legacy = connection.execute(
        text("SELECT kcal, carbs, protein, fat, fiber FROM foodstuff WHERE id=:id"),
        {"id": mixed},
    ).one()
    assert legacy == (
        Decimal("5.4321"),
        None,
        Decimal(4),
        Decimal("6.7891"),
        None,
    )
    columns = {
        column["name"]: column
        for column in inspect(connection).get_columns("foodstuff")
    }
    for name in NUTRIENTS:
        assert columns[name]["nullable"]
        assert (
            columns[name]["type"].precision,
            columns[name]["type"].scale,
        ) == (12, 4)
    assert {
        constraint["name"]
        for constraint in inspect(connection).get_check_constraints("foodstuff")
    } >= {f"ck_foodstuff_{name}_nonnegative" for name in NUTRIENTS}
    for name in NUTRIENTS:
        with pytest.raises(DBAPIError), connection.begin_nested():
            connection.execute(
                text(f"UPDATE foodstuff SET {name}=-1 WHERE id=:id"), {"id": first}
            )
    migration.upgrade()
    assert connection.execute(
        text(
            "SELECT nutrient, value, source_url, source_consulted_on, source_category, is_estimate FROM foodstuff_nutrient WHERE foodstuff_id=:id ORDER BY nutrient"
        ),
        {"id": first},
    ).all() == [
        ("carbs", Decimal(0), None, None, None, None),
        ("fat", Decimal(2), None, None, None, None),
        ("fiber", Decimal(3), None, None, None, None),
        ("kcal", Decimal("99999999.9999"), None, None, None, None),
        ("protein", Decimal("1.2345"), None, None, None, None),
    ]
    assert (
        connection.scalar(
            text("SELECT count(*) FROM foodstuff_nutrient WHERE foodstuff_id=:id"),
            {"id": unknown},
        )
        == 0
    )
    assert connection.execute(
        text(
            "SELECT nutrient, value, source_url, source_consulted_on, source_category, is_estimate FROM foodstuff_nutrient WHERE foodstuff_id=:id ORDER BY nutrient"
        ),
        {"id": mixed},
    ).all() == [
        ("fat", Decimal("6.7891"), None, None, None, None),
        ("kcal", Decimal("5.4321"), None, None, None, None),
        ("protein", Decimal(4), None, None, None, None),
    ]

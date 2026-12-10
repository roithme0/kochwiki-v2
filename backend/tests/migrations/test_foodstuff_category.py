from collections.abc import Callable

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import text

from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import engine
from tests.migrations.helpers import load_migration


def test_category_migration_preserves_rows_and_round_trips(
    provider_user: Callable[[str], UserOut], monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = provider_user("owner")
    migration = load_migration("20261210_33_foodstuff_category.py")
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            operations = Operations(MigrationContext.configure(connection))
            monkeypatch.setattr(migration.op, "get_bind", lambda: connection)
            monkeypatch.setattr(migration.op, "drop_column", operations.drop_column)
            monkeypatch.setattr(migration.op, "add_column", operations.add_column)
            migration.downgrade()
            assert (
                connection.scalar(text("SELECT to_regtype('foodstuff_category_enum')"))
                is None
            )
            row_id = connection.scalar(
                text(
                    "INSERT INTO foodstuff (owner_id, name, unit) VALUES (:owner, 'Apple', 'G') RETURNING id"
                ),
                {"owner": owner.id},
            )
            migration.upgrade()
            assert connection.execute(
                text("SELECT name, unit::text, category FROM foodstuff WHERE id = :id"),
                {"id": row_id},
            ).one() == ("Apple", "G", None)
            values = (
                connection.execute(
                    text(
                        "SELECT enumlabel FROM pg_enum WHERE enumtypid = 'foodstuff_category_enum'::regtype ORDER BY enumsortorder"
                    )
                )
                .scalars()
                .all()
            )
            assert values == [
                "FRUIT",
                "VEGETABLES",
                "EGGS_AND_DAIRY",
                "COLD_CUTS_AND_CHEESE",
                "BREAD_SPREADS_AND_CEREALS",
                "PANTRY_AND_SPECIALTIES",
                "FROZEN",
                "SPICES",
                "BEVERAGES",
            ]
            for value in values:
                connection.execute(
                    text("UPDATE foodstuff SET category = :value WHERE id = :id"),
                    {"value": value, "id": row_id},
                )
            migration.downgrade()
            assert (
                connection.scalar(text("SELECT to_regtype('foodstuff_category_enum')"))
                is None
            )
            migration.upgrade()
            assert (
                connection.scalar(
                    text("SELECT category FROM foodstuff WHERE id = :id"),
                    {"id": row_id},
                )
                is None
            )
        finally:
            transaction.rollback()

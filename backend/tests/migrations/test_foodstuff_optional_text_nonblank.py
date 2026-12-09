from collections.abc import Callable

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import text

from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import engine
from tests.migrations.helpers import load_migration


def test_migration_reports_blank_values_before_adding_constraints(
    provider_user: Callable[[str], UserOut], monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = provider_user("owner")
    migration = load_migration("20261208_31_foodstuff_optional_text_nonblank.py")
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            for column in ("brand", "details"):
                connection.execute(
                    text(
                        f"ALTER TABLE foodstuff DROP CONSTRAINT ck_foodstuff_{column}_nonblank"
                    )
                )
            rows = connection.execute(
                text(
                    "INSERT INTO foodstuff (owner_id, name, brand, details, unit) "
                    "VALUES (:owner, 'Oats', '', NULL, 'G'), "
                    "(:owner, 'Rice', NULL, :blank, 'G') RETURNING id, brand, details"
                ),
                {"owner": owner.id, "blank": "\t\u2003"},
            ).all()
            monkeypatch.setattr(migration.op, "get_bind", lambda: connection)
            with pytest.raises(RuntimeError) as error:
                migration.upgrade()
            assert f"id {rows[0].id}: brand" in str(error.value)
            assert f"id {rows[1].id}: details" in str(error.value)
            assert (
                connection.execute(
                    text("SELECT id, brand, details FROM foodstuff ORDER BY id")
                ).all()
                == rows
            )
            assert (
                connection.execute(
                    text(
                        "SELECT conname FROM pg_constraint WHERE conname IN "
                        "('ck_foodstuff_brand_nonblank', 'ck_foodstuff_details_nonblank')"
                    )
                ).all()
                == []
            )
        finally:
            transaction.rollback()


def test_migration_accepts_valid_values_and_adds_constraints(
    provider_user: Callable[[str], UserOut], monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = provider_user("owner")
    migration = load_migration("20261208_31_foodstuff_optional_text_nonblank.py")
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            for column in ("brand", "details"):
                connection.execute(
                    text(
                        f"ALTER TABLE foodstuff DROP CONSTRAINT ck_foodstuff_{column}_nonblank"
                    )
                )
            connection.execute(
                text(
                    "INSERT INTO foodstuff (owner_id, name, brand, details, unit) "
                    "VALUES (:owner, 'Oats', NULL, ' raw ', 'G'), "
                    "(:owner, 'Rice', 'Brand', NULL, 'G')"
                ),
                {"owner": owner.id},
            )
            monkeypatch.setattr(migration.op, "get_bind", lambda: connection)
            operations = Operations(MigrationContext.configure(connection))
            monkeypatch.setattr(
                migration.op,
                "create_check_constraint",
                operations.create_check_constraint,
            )
            migration.upgrade()
            constraints = (
                connection.execute(
                    text(
                        "SELECT conname FROM pg_constraint WHERE conname IN "
                        "('ck_foodstuff_brand_nonblank', 'ck_foodstuff_details_nonblank')"
                    )
                )
                .scalars()
                .all()
            )
            assert set(constraints) == {
                "ck_foodstuff_brand_nonblank",
                "ck_foodstuff_details_nonblank",
            }
        finally:
            transaction.rollback()

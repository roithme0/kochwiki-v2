import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.infrastructure.database.session import engine
from tests.foodstuffs.helpers import create_foodstuff
from tests.migrations.helpers import load_migration
from tests.recipes.helpers import create_recipe


@pytest.mark.parametrize("table", ["ingredient", "step"])
@pytest.mark.usefixtures("signed_in_user")
def test_database_rejects_index_above_limit(client: TestClient, table: str) -> None:
    foodstuff = create_foodstuff(client)
    create_recipe(client, "Recipe", foodstuff["id"])
    with (
        engine.begin() as connection,
        pytest.raises(IntegrityError),
        connection.begin_nested(),
    ):
        connection.execute(text(f'UPDATE {table} SET "index" = 100'))


@pytest.mark.parametrize("table", ["ingredient", "step"])
@pytest.mark.usefixtures("signed_in_user")
def test_migration_reports_existing_violations_before_adding_constraints(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, table: str
) -> None:
    foodstuff = create_foodstuff(client)
    create_recipe(client, "Recipe", foodstuff["id"])
    migration = load_migration("20261206_28_cap_recipe_indexes.py")
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(
                text("ALTER TABLE ingredient DROP CONSTRAINT ck_ingredient_index_max")
            )
            connection.execute(
                text("ALTER TABLE step DROP CONSTRAINT ck_step_index_max")
            )
            connection.execute(text(f'UPDATE {table} SET "index" = 100'))
            monkeypatch.setattr(migration.op, "get_bind", lambda: connection)
            with pytest.raises(RuntimeError, match="resolve them before migrating"):
                migration.upgrade()
            constraints = connection.execute(
                text(
                    "SELECT conname FROM pg_constraint WHERE conname IN ('ck_ingredient_index_max', 'ck_step_index_max')"
                )
            ).all()
            assert constraints == []
        finally:
            transaction.rollback()

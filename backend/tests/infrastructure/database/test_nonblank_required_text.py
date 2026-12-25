import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.infrastructure.database.session import engine
from tests.foodstuffs.helpers import create_foodstuff
from tests.recipes.helpers import create_recipe


@pytest.mark.parametrize(
    "table,column",
    [("recipe_version", "name"), ("step", "description"), ("foodstuff", "name")],
)
@pytest.mark.parametrize("value", ["", " \t\n", "\u2003\u00a0"])
@pytest.mark.usefixtures("signed_in_user")
def test_database_rejects_blank_required_text(
    client: TestClient, table: str, column: str, value: str
) -> None:
    foodstuff = create_foodstuff(client)
    create_recipe(client, "Recipe", foodstuff["id"])
    with engine.begin() as connection:
        assert (
            connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one() > 0
        )
        with pytest.raises(IntegrityError), connection.begin_nested():
            connection.execute(
                text(f"UPDATE {table} SET {column} = :value"), {"value": value}
            )


@pytest.mark.parametrize("column", ["brand", "details"])
@pytest.mark.parametrize("value", ["", " \t\n", "\u2003\u00a0"])
@pytest.mark.usefixtures("signed_in_user")
def test_database_rejects_blank_optional_text(
    client: TestClient, column: str, value: str
) -> None:
    foodstuff = create_foodstuff(client)
    with (
        engine.begin() as connection,
        pytest.raises(IntegrityError),
        connection.begin_nested(),
    ):
        connection.execute(
            text(f"UPDATE foodstuff SET {column} = :value WHERE id = :id"),
            {"value": value, "id": foodstuff["id"]},
        )


@pytest.mark.parametrize("column", ["brand", "details"])
@pytest.mark.parametrize("value", [None, " Oats \t", "\u2003Oats\u00a0"])
@pytest.mark.usefixtures("signed_in_user")
def test_database_accepts_null_or_nonblank_optional_text(
    client: TestClient, column: str, value: str | None
) -> None:
    foodstuff = create_foodstuff(client)
    with engine.begin() as connection:
        connection.execute(
            text(f"UPDATE foodstuff SET {column} = :value WHERE id = :id"),
            {"value": value, "id": foodstuff["id"]},
        )
        stored = connection.execute(
            text(f"SELECT {column} FROM foodstuff WHERE id = :id"),
            {"id": foodstuff["id"]},
        ).scalar_one()
        assert stored == value

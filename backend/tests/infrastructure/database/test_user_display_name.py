import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.identity.schemas.user import UserOut
from app.infrastructure.database.session import engine


def test_database_rejects_empty_user_display_name(signed_in_user: UserOut) -> None:
    with (
        engine.begin() as connection,
        pytest.raises(IntegrityError),
        connection.begin_nested(),
    ):
        connection.execute(
            text('UPDATE "user" SET display_name = :name WHERE id = :id'),
            {"name": "", "id": signed_in_user.id},
        )


def test_database_accepts_whitespace_user_display_name(signed_in_user: UserOut) -> None:
    with engine.begin() as connection:
        display_name = connection.execute(
            text(
                'UPDATE "user" SET display_name = :name WHERE id = :id '
                "RETURNING display_name"
            ),
            {"name": "   ", "id": signed_in_user.id},
        ).scalar_one()
    assert display_name == "   "

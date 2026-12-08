import pytest
from sqlalchemy import text

from app.infrastructure.database.session import engine
from app.infrastructure.database.text_constraints import min_trimmed_length_check


@pytest.mark.parametrize(
    "value,expected",
    [
        ("", False),
        ("\u2003a\u00a0", False),
        ("\u2003ab\u00a0", True),
        (" a b ", True),
        (None, None),
    ],
)
def test_min_trimmed_length_check(value: str | None, expected: bool | None) -> None:
    expression = min_trimmed_length_check("value", 2)
    with engine.connect() as connection:
        actual = connection.execute(
            text(
                f"SELECT {expression} FROM (SELECT CAST(:value AS text) AS value) AS input"
            ),
            {"value": value},
        ).scalar_one()
    assert actual is expected

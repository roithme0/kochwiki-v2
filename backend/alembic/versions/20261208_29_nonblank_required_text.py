"""Require meaningful names and step descriptions."""

from collections.abc import Sequence

from alembic import op

revision: str = "20261208_29"
down_revision: str | None = "20261206_28"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

# Freeze the whitespace set used by Python str.strip at the time of this migration.
SQL_WHITESPACE = r"U&'\0009\000A\000B\000C\000D\001C\001D\001E\001F\0020\0085\00A0\1680\2000\2001\2002\2003\2004\2005\2006\2007\2008\2009\200A\2028\2029\202F\205F\3000'"


def upgrade() -> None:
    for table, column, constraint in (
        ("recipe_version", "name", "ck_recipe_version_name_nonblank"),
        ("step", "description", "ck_step_description_nonblank"),
        ("foodstuff", "name", "ck_foodstuff_name_nonblank"),
    ):
        op.create_check_constraint(
            constraint, table, f"length(btrim({column}, {SQL_WHITESPACE})) > 0"
        )


def downgrade() -> None:
    for table, constraint in (
        ("foodstuff", "ck_foodstuff_name_nonblank"),
        ("step", "ck_step_description_nonblank"),
        ("recipe_version", "ck_recipe_version_name_nonblank"),
    ):
        op.drop_constraint(constraint, table, type_="check")

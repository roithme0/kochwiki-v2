"""Require optional foodstuff text to be nonblank when present."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261208_31"
down_revision: str | None = "20261208_30"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

SQL_WHITESPACE = r"U&'\0009\000A\000B\000C\000D\001C\001D\001E\001F\0020\0085\00A0\1680\2000\2001\2002\2003\2004\2005\2006\2007\2008\2009\200A\2028\2029\202F\205F\3000'"


def upgrade() -> None:
    invalid_rows = op.get_bind().execute(sa.text(f"""
            SELECT id,
                   brand IS NOT NULL AND length(btrim(brand, {SQL_WHITESPACE})) = 0 AS blank_brand,
                   details IS NOT NULL AND length(btrim(details, {SQL_WHITESPACE})) = 0 AS blank_details
            FROM foodstuff
            WHERE (brand IS NOT NULL AND length(btrim(brand, {SQL_WHITESPACE})) = 0)
               OR (details IS NOT NULL AND length(btrim(details, {SQL_WHITESPACE})) = 0)
            ORDER BY id
            """)).all()
    if invalid_rows:
        affected = []
        for row in invalid_rows:
            fields = []
            if row.blank_brand:
                fields.append("brand")
            if row.blank_details:
                fields.append("details")
            affected.append(f"id {row.id}: {', '.join(fields)}")
        raise RuntimeError(
            f"Cannot enforce foodstuff optional text constraints: blank values in {'; '.join(affected)}. "
            "Replace blank values with NULL or nonblank text before retrying."
        )

    for column in ("brand", "details"):
        op.create_check_constraint(
            f"ck_foodstuff_{column}_nonblank",
            "foodstuff",
            f"{column} IS NULL OR length(btrim({column}, {SQL_WHITESPACE})) > 0",
        )


def downgrade() -> None:
    for column in ("details", "brand"):
        op.drop_constraint(
            f"ck_foodstuff_{column}_nonblank", "foodstuff", type_="check"
        )

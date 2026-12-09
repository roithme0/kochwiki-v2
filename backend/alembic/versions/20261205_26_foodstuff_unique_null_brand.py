"""Treat unbranded foodstuffs with the same owner and name as duplicates."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261205_26"
down_revision: str | None = "20261203_25"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    connection = op.get_bind()
    duplicates = connection.scalar(sa.text("""
            SELECT EXISTS (
                SELECT 1 FROM foodstuff WHERE brand IS NULL
                GROUP BY owner_id, name HAVING count(*) > 1
            )
        """))
    if duplicates:
        raise RuntimeError(
            "Cannot enforce foodstuff uniqueness: duplicate unbranded foodstuffs "
            "exist for the same owner and name; resolve them before migrating"
        )
    op.drop_constraint("uq_foodstuff_owner_name_brand", "foodstuff", type_="unique")
    op.create_unique_constraint(
        "uq_foodstuff_owner_name_brand",
        "foodstuff",
        ["owner_id", "name", "brand"],
        postgresql_nulls_not_distinct=True,
    )


def downgrade() -> None:
    op.drop_constraint("uq_foodstuff_owner_name_brand", "foodstuff", type_="unique")
    op.create_unique_constraint(
        "uq_foodstuff_owner_name_brand", "foodstuff", ["owner_id", "name", "brand"]
    )

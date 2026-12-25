"""Move foodstuff nutrition values to cited nutrient rows."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261223_35"
down_revision: str | None = "20261216_34"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

NUTRIENTS = ("kcal", "carbs", "protein", "fat", "fiber")


def upgrade() -> None:
    op.execute("LOCK TABLE foodstuff IN ACCESS EXCLUSIVE MODE")
    op.create_table(
        "foodstuff_nutrient",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "foodstuff_id",
            sa.Integer(),
            sa.ForeignKey("foodstuff.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("nutrient", sa.String(10), nullable=False),
        sa.Column("value", sa.Numeric(12, 4), nullable=False),
        sa.Column("source_url", sa.String(), nullable=True),
        sa.Column("source_consulted_on", sa.Date(), nullable=True),
        sa.Column("source_category", sa.String(20), nullable=True),
        sa.Column("is_estimate", sa.Boolean(), nullable=True),
        sa.UniqueConstraint("foodstuff_id", "nutrient", name="uq_foodstuff_nutrient"),
        sa.CheckConstraint(
            "nutrient IN ('kcal', 'carbs', 'protein', 'fat', 'fiber')",
            name="ck_foodstuff_nutrient_key",
        ),
        sa.CheckConstraint(
            "value >= 0 AND value <> 'NaN'::numeric", name="ck_foodstuff_nutrient_value"
        ),
        sa.CheckConstraint(
            "source_category IS NULL OR source_category IN ('manufacturer', 'retailer', 'third_party')",
            name="ck_foodstuff_nutrient_category",
        ),
        sa.CheckConstraint(
            "(source_url IS NULL AND source_consulted_on IS NULL AND source_category IS NULL AND is_estimate IS NULL) OR (source_url IS NOT NULL AND source_consulted_on IS NOT NULL AND source_category IS NOT NULL AND is_estimate IS NOT NULL)",
            name="ck_foodstuff_nutrient_citation_complete",
        ),
    )
    for nutrient in NUTRIENTS:
        op.execute(
            f"INSERT INTO foodstuff_nutrient (foodstuff_id, nutrient, value) SELECT id, '{nutrient}', {nutrient} FROM foodstuff WHERE {nutrient} IS NOT NULL"
        )
        op.drop_constraint(
            f"ck_foodstuff_{nutrient}_nonnegative", "foodstuff", type_="check"
        )
        op.drop_column("foodstuff", nutrient)


def downgrade() -> None:
    for nutrient in NUTRIENTS:
        op.add_column(
            "foodstuff", sa.Column(nutrient, sa.Numeric(12, 4), nullable=True)
        )
        op.create_check_constraint(
            f"ck_foodstuff_{nutrient}_nonnegative",
            "foodstuff",
            f"{nutrient} IS NULL OR {nutrient} >= 0",
        )
        op.execute(
            f"UPDATE foodstuff SET {nutrient} = n.value FROM foodstuff_nutrient AS n WHERE n.foodstuff_id = foodstuff.id AND n.nutrient = '{nutrient}'"
        )
    op.drop_table("foodstuff_nutrient")

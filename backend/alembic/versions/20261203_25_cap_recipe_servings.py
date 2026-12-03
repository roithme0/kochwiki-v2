"""Cap stored servings at 99 and constrain preparation time to 1–999 minutes."""

from collections.abc import Sequence

from alembic import op

revision: str = "20261203_25"
down_revision: str | None = "20261104_24"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.execute("UPDATE recipe_version SET servings = 99 WHERE servings > 99")
    op.execute("UPDATE recipe_version SET preptime = 1 WHERE preptime < 1")
    op.execute("UPDATE recipe_version SET preptime = 999 WHERE preptime > 999")
    op.create_check_constraint(
        "ck_recipe_version_servings_max", "recipe_version", "servings <= 99"
    )
    op.create_check_constraint(
        "ck_recipe_version_preptime_positive", "recipe_version", "preptime >= 1"
    )
    op.create_check_constraint(
        "ck_recipe_version_preptime_max", "recipe_version", "preptime <= 999"
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_recipe_version_preptime_max", "recipe_version", type_="check"
    )
    op.drop_constraint(
        "ck_recipe_version_preptime_positive", "recipe_version", type_="check"
    )
    op.drop_constraint(
        "ck_recipe_version_servings_max", "recipe_version", type_="check"
    )

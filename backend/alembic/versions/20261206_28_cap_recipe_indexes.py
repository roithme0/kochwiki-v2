"""Enforce maximum ingredient and step indexes."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261206_28"
down_revision: str | None = "20261205_27"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    connection = op.get_bind()
    connection.execute(sa.text("LOCK TABLE ingredient, step IN ACCESS EXCLUSIVE MODE"))
    ingredient_violations = connection.execute(
        sa.text('SELECT count(*) FROM ingredient WHERE "index" > 99')
    ).scalar_one()
    step_violations = connection.execute(
        sa.text('SELECT count(*) FROM step WHERE "index" > 99')
    ).scalar_one()
    if ingredient_violations or step_violations:
        raise RuntimeError(
            "Cannot enforce recipe index limits: "
            f"{ingredient_violations} ingredients and {step_violations} steps "
            "have an index above 99; resolve them before migrating"
        )
    op.create_check_constraint("ck_ingredient_index_max", "ingredient", '"index" <= 99')
    op.create_check_constraint("ck_step_index_max", "step", '"index" <= 99')


def downgrade() -> None:
    op.drop_constraint("ck_step_index_max", "step", type_="check")
    op.drop_constraint("ck_ingredient_index_max", "ingredient", type_="check")

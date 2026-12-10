"""Add optional foodstuff category."""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "20261210_33"
down_revision: str | None = "20261208_32"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

category_enum = postgresql.ENUM(
    "FRUIT",
    "VEGETABLES",
    "EGGS_AND_DAIRY",
    "COLD_CUTS_AND_CHEESE",
    "BREAD_SPREADS_AND_CEREALS",
    "PANTRY_AND_SPECIALTIES",
    "FROZEN",
    "SPICES",
    "BEVERAGES",
    name="foodstuff_category_enum",
    create_type=False,
)


def upgrade() -> None:
    category_enum.create(op.get_bind(), checkfirst=False)
    op.add_column("foodstuff", sa.Column("category", category_enum, nullable=True))


def downgrade() -> None:
    op.drop_column("foodstuff", "category")
    category_enum.drop(op.get_bind(), checkfirst=False)

"""Require a nonempty user display name."""

from collections.abc import Sequence

from alembic import op

revision: str = "20261208_30"
down_revision: str | None = "20261208_29"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_user_display_name_nonempty", "user", "length(display_name) >= 1"
    )


def downgrade() -> None:
    op.drop_constraint("ck_user_display_name_nonempty", "user", type_="check")

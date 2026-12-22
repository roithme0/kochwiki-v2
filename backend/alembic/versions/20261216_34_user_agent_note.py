"""Add an optional recipe agent note to local user profiles."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261216_34"
down_revision: str | None = "20261210_33"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("user", sa.Column("agent_note", sa.String(2000), nullable=True))


def downgrade() -> None:
    op.drop_column("user", "agent_note")

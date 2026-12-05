"""Normalize foodstuff names, brands, and details."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261205_27"
down_revision: str | None = "20261205_26"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    connection = op.get_bind()
    connection.execute(sa.text("LOCK TABLE foodstuff IN ACCESS EXCLUSIVE MODE"))
    rows = connection.execute(
        sa.text("SELECT id, owner_id, name, brand, details FROM foodstuff")
    )
    identities: set[tuple[int, str, str | None]] = set()
    updates: list[dict[str, int | str | None]] = []
    for row in rows:
        name: str = row.name.strip()
        brand: str | None = row.brand.strip() or None if row.brand is not None else None
        details: str | None = (
            row.details.strip() or None if row.details is not None else None
        )
        if not name:
            raise RuntimeError(
                "Cannot normalize foodstuffs: a foodstuff has a blank name; "
                "resolve it before migrating"
            )
        identity = (row.owner_id, name, brand)
        if identity in identities:
            raise RuntimeError(
                "Cannot normalize foodstuffs: normalized names and brands would "
                "create duplicates for the same owner; resolve them before migrating"
            )
        identities.add(identity)
        if (name, brand, details) != (row.name, row.brand, row.details):
            updates.append(
                {"id": row.id, "name": name, "brand": brand, "details": details}
            )
    if updates:
        connection.execute(
            sa.text(
                "UPDATE foodstuff SET name = :name, brand = :brand, "
                "details = :details WHERE id = :id"
            ),
            updates,
        )


def downgrade() -> None:
    pass

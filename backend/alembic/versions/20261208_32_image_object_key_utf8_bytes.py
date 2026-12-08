"""Limit image object keys to 1024 UTF-8 bytes."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261208_32"
down_revision: str | None = "20261208_31"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    invalid_rows = op.get_bind().execute(sa.text("""
            SELECT id, octet_length(convert_to(object_key, 'UTF8')) AS byte_length
            FROM image_asset
            WHERE octet_length(convert_to(object_key, 'UTF8')) > 1024
            ORDER BY id
            """)).all()
    if invalid_rows:
        affected = "; ".join(
            f"id {row.id}: {row.byte_length} bytes" for row in invalid_rows
        )
        raise RuntimeError(
            "Cannot enforce image object key UTF-8 byte limit: "
            f"{affected}. Reduce the affected keys to at most 1024 bytes before retrying."
        )

    op.create_check_constraint(
        "ck_image_asset_object_key_utf8_bytes",
        "image_asset",
        "octet_length(convert_to(object_key, 'UTF8')) <= 1024",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_image_asset_object_key_utf8_bytes", "image_asset", type_="check"
    )

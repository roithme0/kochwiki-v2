from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import text

from app.infrastructure.database.session import engine
from tests.migrations.helpers import load_migration

INSERT_IMAGE = text(
    "INSERT INTO image_asset "
    "(id, kind, object_key, content_type, size, width, height, sha256, created_at) "
    "VALUES (:id, 'recipe', :key, 'image/png', 1, 1, 1, :sha256, now())"
)


def test_migration_reports_invalid_keys_without_changing_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    migration = load_migration("20261208_32_image_object_key_utf8_bytes.py")
    image_id = uuid4()
    key = "é" * 513
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(
                text(
                    "ALTER TABLE image_asset DROP CONSTRAINT ck_image_asset_object_key_utf8_bytes"
                )
            )
            connection.execute(
                INSERT_IMAGE, {"id": image_id, "key": key, "sha256": "0" * 64}
            )
            monkeypatch.setattr(migration.op, "get_bind", lambda: connection)
            with pytest.raises(RuntimeError) as error:
                migration.upgrade()
            assert str(image_id) in str(error.value)
            assert "1026 bytes" in str(error.value)
            assert (
                connection.execute(
                    text("SELECT object_key FROM image_asset WHERE id = :id"),
                    {"id": image_id},
                ).scalar_one()
                == key
            )
            assert not connection.execute(
                text(
                    "SELECT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_image_asset_object_key_utf8_bytes')"
                )
            ).scalar_one()
        finally:
            transaction.rollback()


def test_migration_accepts_multibyte_key_at_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    migration = load_migration("20261208_32_image_object_key_utf8_bytes.py")
    image_id = uuid4()
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(
                text(
                    "ALTER TABLE image_asset DROP CONSTRAINT ck_image_asset_object_key_utf8_bytes"
                )
            )
            connection.execute(
                INSERT_IMAGE, {"id": image_id, "key": "é" * 512, "sha256": "0" * 64}
            )
            monkeypatch.setattr(migration.op, "get_bind", lambda: connection)
            operations = Operations(MigrationContext.configure(connection))
            monkeypatch.setattr(
                migration.op,
                "create_check_constraint",
                operations.create_check_constraint,
            )
            migration.upgrade()
            assert connection.execute(
                text(
                    "SELECT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_image_asset_object_key_utf8_bytes')"
                )
            ).scalar_one()
        finally:
            transaction.rollback()

from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError

from app.infrastructure.database.session import engine
from app.infrastructure.storage.storage import Storage


@pytest.mark.parametrize(
    "key,accepted",
    [("a" * 1024, True), ("a" * 1025, False), ("é" * 512, True), ("é" * 513, False)],
)
def test_storage_object_key_utf8_length(key: str, accepted: bool) -> None:
    if accepted:
        Storage._validate_key(key)
    else:
        with pytest.raises(ValueError, match="Invalid storage object key"):
            Storage._validate_key(key)


@pytest.mark.parametrize(
    "key,accepted",
    [("a" * 1024, True), ("a" * 1025, False), ("é" * 512, True), ("é" * 513, False)],
)
def test_image_object_key_utf8_length_in_database(key: str, accepted: bool) -> None:
    statement = text(
        "INSERT INTO image_asset "
        "(id, kind, object_key, content_type, size, width, height, sha256, created_at) "
        "VALUES (:id, 'recipe', :key, 'image/png', 1, 1, 1, :sha256, now())"
    )
    with engine.begin() as connection:
        if accepted:
            connection.execute(
                statement, {"id": uuid4(), "key": key, "sha256": "0" * 64}
            )
        else:
            with pytest.raises((IntegrityError, DataError)), connection.begin_nested():
                connection.execute(
                    statement, {"id": uuid4(), "key": key, "sha256": "0" * 64}
                )

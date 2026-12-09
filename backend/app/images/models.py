from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.images.config import (
    IMAGE_CONTENT_TYPE,
    MAX_IMAGE_BYTES,
    MAX_IMAGE_SIDE,
    MIN_IMAGE_BYTES,
    MIN_IMAGE_SIDE,
    SHA256_HEX_LENGTH,
)
from app.infrastructure.database.base import Base
from app.infrastructure.storage.config import MAX_OBJECT_KEY_UTF8_BYTES


class ImageKind(StrEnum):
    RECIPE = "recipe"
    FOODSTUFF = "foodstuff"


class OwnedImageUpload(Base):
    __abstract__ = True

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    uploader_id: Mapped[int] = mapped_column(
        ForeignKey("user.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ImageAsset(Base):
    __tablename__ = "image_asset"
    __table_args__ = (
        UniqueConstraint("kind", "object_key", name="uq_image_asset_kind_object_key"),
        CheckConstraint(
            f"octet_length(convert_to(object_key, 'UTF8')) <= {MAX_OBJECT_KEY_UTF8_BYTES}",
            name="ck_image_asset_object_key_utf8_bytes",
        ),
        CheckConstraint(
            f"size BETWEEN {MIN_IMAGE_BYTES} AND {MAX_IMAGE_BYTES}",
            name="ck_image_asset_size",
        ),
        CheckConstraint(
            f"width BETWEEN {MIN_IMAGE_SIDE} AND {MAX_IMAGE_SIDE}",
            name="ck_image_asset_width",
        ),
        CheckConstraint(
            f"height BETWEEN {MIN_IMAGE_SIDE} AND {MAX_IMAGE_SIDE}",
            name="ck_image_asset_height",
        ),
        CheckConstraint(
            f"content_type = '{IMAGE_CONTENT_TYPE}'", name="ck_image_asset_content_type"
        ),
        CheckConstraint(
            f"length(sha256) = {SHA256_HEX_LENGTH}", name="ck_image_asset_sha256"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    uploader_id: Mapped[int | None] = mapped_column(
        ForeignKey("user.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    kind: Mapped[ImageKind] = mapped_column(
        Enum(
            ImageKind,
            native_enum=False,
            create_constraint=True,
            name="ck_image_asset_kind",
            values_callable=lambda kinds: [kind.value for kind in kinds],
        ),
        nullable=False,
    )
    object_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    content_type: Mapped[str] = mapped_column(String(32), nullable=False)
    size: Mapped[int] = mapped_column(nullable=False)
    width: Mapped[int] = mapped_column(nullable=False)
    height: Mapped[int] = mapped_column(nullable=False)
    sha256: Mapped[str] = mapped_column(String(SHA256_HEX_LENGTH), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

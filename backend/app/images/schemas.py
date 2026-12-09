from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.images.config import IMAGE_CONTENT_TYPE, ImageContentType
from app.infrastructure.storage.storage import PresignedTransfer


class ImageUploadOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    uploadId: UUID
    url: str = Field(repr=False)
    method: Literal["PUT"]
    headers: dict[str, str]
    expiresIn: int


class ImageOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    contentType: ImageContentType
    size: int
    width: int
    height: int
    createdAt: datetime


@dataclass(frozen=True)
class ImageUpload:
    id: UUID
    transfer: PresignedTransfer


@dataclass(frozen=True)
class ValidatedImage:
    id: UUID
    object_key: str
    size: int
    width: int
    height: int
    sha256: str
    created_at: datetime
    content_type: str = IMAGE_CONTENT_TYPE
    cleanup_pending: bool = False

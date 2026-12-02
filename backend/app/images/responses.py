from http import HTTPStatus
from uuid import UUID

from fastapi import HTTPException, Response
from sqlalchemy.orm import Session

from app.images.config import IMAGE_CONTENT_TYPE
from app.images.schemas import ImageOut, ImageUploadOut
from app.images.transfers import (
    ImagePersistenceFailed,
    ImageTransfers,
    ImageUploadNotFound,
    InvalidImage,
)
from app.images.uploads import ImageUploads
from app.infrastructure.storage.storage import StorageUnavailable


def image_content_response(
    transfers: ImageTransfers, session: Session, image_id: UUID, *, not_found: str
) -> Response:
    try:
        target = transfers.content_handoff(session, image_id)
    except StorageUnavailable:
        raise HTTPException(
            HTTPStatus.SERVICE_UNAVAILABLE,
            "Image storage is unavailable",
            headers={"Cache-Control": "no-store"},
        ) from None
    if target is None:
        raise HTTPException(
            HTTPStatus.NOT_FOUND, not_found, headers={"Cache-Control": "no-store"}
        )
    return Response(headers={"X-Accel-Redirect": target})


def begin_image_upload_response(uploads: ImageUploads, user_id: int) -> ImageUploadOut:
    try:
        upload = uploads.begin(user_id)
    except StorageUnavailable:
        raise HTTPException(
            HTTPStatus.SERVICE_UNAVAILABLE, "Image storage is unavailable"
        ) from None
    except ImagePersistenceFailed:
        raise HTTPException(
            HTTPStatus.SERVICE_UNAVAILABLE, "Image upload could not be started"
        ) from None
    return ImageUploadOut(
        uploadId=upload.id,
        url=upload.transfer.url,
        method=upload.transfer.method,
        headers={"Content-Type": IMAGE_CONTENT_TYPE},
        expiresIn=upload.transfer.expires_in,
    )


def complete_image_upload_response(
    uploads: ImageUploads, upload_id: UUID, user_id: int
) -> ImageOut:
    try:
        image = uploads.complete(upload_id, user_id)
    except ImageUploadNotFound:
        raise HTTPException(
            HTTPStatus.NOT_FOUND, "Upload has not been received"
        ) from None
    except InvalidImage as error:
        raise HTTPException(HTTPStatus.BAD_REQUEST, str(error)) from None
    except (StorageUnavailable, ImagePersistenceFailed):
        raise HTTPException(
            HTTPStatus.SERVICE_UNAVAILABLE, "Image upload could not be completed"
        ) from None
    return ImageOut(
        id=image.id,
        contentType=IMAGE_CONTENT_TYPE,
        size=image.size,
        width=image.width,
        height=image.height,
        createdAt=image.created_at,
    )

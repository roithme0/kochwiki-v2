from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.schemas.errors import (
    AUTHENTICATION_RESPONSES,
    FORBIDDEN_RESPONSE,
    ErrorResponse,
)
from app.foodstuffs.services.image_uploads import FoodstuffImageUploads
from app.identity.dependencies import require_current_user
from app.identity.models.user import User
from app.images.config import IMAGE_CONTENT_TYPE, IMAGE_UPLOAD_POLICY
from app.images.dependencies import image_storage
from app.images.models import ImageKind
from app.images.responses import (
    begin_image_upload_response,
    complete_image_upload_response,
    image_content_response,
)
from app.images.schemas import ImageOut, ImageUploadOut
from app.images.transfers import ImageTransfers
from app.infrastructure.database.session import SessionLocal, get_db
from app.infrastructure.storage.storage import Storage

router = APIRouter(
    dependencies=[Depends(require_current_user)],
    responses={
        **AUTHENTICATION_RESPONSES,
        HTTPStatus.SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "Login not configured or image transfer unavailable",
        },
    },
)


def get_foodstuff_image_storage(request: Request) -> Storage:
    return image_storage(request, ImageKind.FOODSTUFF)


def get_foodstuff_image_transfers(
    storage: Annotated[Storage, Depends(get_foodstuff_image_storage)],
) -> ImageTransfers:
    return ImageTransfers(storage, kind=ImageKind.FOODSTUFF)


def get_foodstuff_image_uploads(
    transfers: Annotated[ImageTransfers, Depends(get_foodstuff_image_transfers)],
) -> FoodstuffImageUploads:
    return FoodstuffImageUploads(transfers, SessionLocal)


@router.get(
    "/foodstuff-images/{image_id}/content",
    response_class=Response,
    responses={
        HTTPStatus.OK: {
            "content": {
                IMAGE_CONTENT_TYPE: {"schema": {"type": "string", "format": "binary"}}
            }
        },
        HTTPStatus.NOT_FOUND: {"model": ErrorResponse},
    },
)
def image_content(
    image_id: UUID,
    transfers: Annotated[ImageTransfers, Depends(get_foodstuff_image_transfers)],
    session: Annotated[Session, Depends(get_db, scope="function")],
) -> Response:
    return image_content_response(
        transfers, session, image_id, not_found="Foodstuff image not found"
    )


@router.post(
    "/foodstuff-image-uploads",
    responses=FORBIDDEN_RESPONSE,
    openapi_extra={"x-image-upload-policy": IMAGE_UPLOAD_POLICY},
)
def begin_upload(
    user: Annotated[User, Depends(require_current_user)],
    uploads: Annotated[FoodstuffImageUploads, Depends(get_foodstuff_image_uploads)],
) -> ImageUploadOut:
    return begin_image_upload_response(uploads, user.id)


@router.post(
    "/foodstuff-image-uploads/{upload_id}/complete",
    responses={
        **FORBIDDEN_RESPONSE,
        HTTPStatus.BAD_REQUEST: {"model": ErrorResponse},
        HTTPStatus.NOT_FOUND: {"model": ErrorResponse},
    },
)
def complete_upload(
    upload_id: UUID,
    user: Annotated[User, Depends(require_current_user)],
    uploads: Annotated[FoodstuffImageUploads, Depends(get_foodstuff_image_uploads)],
) -> ImageOut:
    return complete_image_upload_response(uploads, upload_id, user.id)

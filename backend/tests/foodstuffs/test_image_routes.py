from datetime import datetime
from http import HTTPStatus
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.foodstuffs.routes.images import (
    get_foodstuff_image_transfers,
    get_foodstuff_image_uploads,
)
from app.foodstuffs.services.image_uploads import FoodstuffImageUploads
from app.identity.models.user import User
from app.images.schemas import ImageUpload, ValidatedImage
from app.images.transfers import (
    ImagePersistenceFailed,
    ImageTransfers,
    ImageUploadNotFound,
    InvalidImage,
)
from app.infrastructure.storage.storage import PresignedTransfer, StorageUnavailable


@pytest.fixture
def transfers(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> Mock:
    service = Mock(spec=ImageTransfers)
    monkeypatch.setitem(
        client.app.dependency_overrides, get_foodstuff_image_transfers, lambda: service
    )
    return service


def test_image_content_returns_handoff(
    client: TestClient, route_dependencies: tuple[User, Session], transfers: Mock
) -> None:
    _, session = route_dependencies
    image_id = uuid4()
    target = "/_image/storage.example?image.png?signature=example"
    transfers.content_handoff.return_value = target

    response = client.get(f"/foodstuff-images/{image_id}/content")

    assert response.status_code == HTTPStatus.OK
    assert response.content == b""
    assert response.headers["x-accel-redirect"] == target
    assert response.headers.get("cache-control") != "no-store"
    transfers.content_handoff.assert_called_once_with(session, image_id)


def test_image_content_returns_not_found(
    client: TestClient, route_dependencies: tuple[User, Session], transfers: Mock
) -> None:
    transfers.content_handoff.return_value = None

    response = client.get(f"/foodstuff-images/{uuid4()}/content")

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {"detail": "Foodstuff image not found"}
    assert response.headers["cache-control"] == "no-store"
    assert "x-accel-redirect" not in response.headers


def test_image_content_returns_storage_unavailable(
    client: TestClient, route_dependencies: tuple[User, Session], transfers: Mock
) -> None:
    transfers.content_handoff.side_effect = StorageUnavailable("private details")

    response = client.get(f"/foodstuff-images/{uuid4()}/content")

    assert response.status_code == HTTPStatus.SERVICE_UNAVAILABLE
    assert response.json() == {"detail": "Image storage is unavailable"}
    assert response.headers["cache-control"] == "no-store"
    assert "x-accel-redirect" not in response.headers


@pytest.fixture
def uploads(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> Mock:
    service = Mock(spec=FoodstuffImageUploads)
    monkeypatch.setitem(
        client.app.dependency_overrides, get_foodstuff_image_uploads, lambda: service
    )
    return service


def test_begin_upload_returns_transfer_for_current_user(
    client: TestClient, route_dependencies: tuple[User, Session], uploads: Mock
) -> None:
    user, _ = route_dependencies
    upload = ImageUpload(
        id=uuid4(),
        transfer=PresignedTransfer("https://storage.example/upload", "PUT", 300),
    )
    uploads.begin.return_value = upload

    response = client.post("/foodstuff-image-uploads")

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {
        "uploadId": str(upload.id),
        "url": upload.transfer.url,
        "method": upload.transfer.method,
        "headers": {"Content-Type": "image/png"},
        "expiresIn": upload.transfer.expires_in,
    }
    uploads.begin.assert_called_once_with(user.id)


@pytest.mark.parametrize(
    ("error", "detail"),
    [
        (StorageUnavailable("private details"), "Image storage is unavailable"),
        (
            ImagePersistenceFailed(cleanup_pending=False),
            "Image upload could not be started",
        ),
    ],
)
def test_begin_upload_returns_service_errors(
    client: TestClient,
    route_dependencies: tuple[User, Session],
    uploads: Mock,
    error: Exception,
    detail: str,
) -> None:
    uploads.begin.side_effect = error

    response = client.post("/foodstuff-image-uploads")

    assert response.status_code == HTTPStatus.SERVICE_UNAVAILABLE
    assert response.json() == {"detail": detail}


def test_complete_upload_returns_image_for_current_user(
    client: TestClient, route_dependencies: tuple[User, Session], uploads: Mock
) -> None:
    user, _ = route_dependencies
    upload_id = uuid4()
    image = ValidatedImage(
        id=uuid4(),
        object_key="images/example.png",
        size=1024,
        width=100,
        height=200,
        sha256="a" * 64,
        created_at=datetime.fromisoformat("2026-01-02T03:04:05+01:00"),
    )
    uploads.complete.return_value = image

    response = client.post(f"/foodstuff-image-uploads/{upload_id}/complete")

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {
        "id": str(image.id),
        "contentType": "image/png",
        "size": image.size,
        "width": image.width,
        "height": image.height,
        "createdAt": image.created_at.isoformat(),
    }
    uploads.complete.assert_called_once_with(upload_id, user.id)


@pytest.mark.parametrize(
    ("error", "status", "detail"),
    [
        (ImageUploadNotFound(), HTTPStatus.NOT_FOUND, "Upload has not been received"),
        (InvalidImage("Invalid image"), HTTPStatus.BAD_REQUEST, "Invalid image"),
        (
            StorageUnavailable("private details"),
            HTTPStatus.SERVICE_UNAVAILABLE,
            "Image upload could not be completed",
        ),
        (
            ImagePersistenceFailed(cleanup_pending=False),
            HTTPStatus.SERVICE_UNAVAILABLE,
            "Image upload could not be completed",
        ),
    ],
)
def test_complete_upload_returns_service_errors(
    client: TestClient,
    route_dependencies: tuple[User, Session],
    uploads: Mock,
    error: Exception,
    status: HTTPStatus,
    detail: str,
) -> None:
    uploads.complete.side_effect = error

    response = client.post(f"/foodstuff-image-uploads/{uuid4()}/complete")

    assert response.status_code == status
    assert response.json() == {"detail": detail}


def test_complete_upload_rejects_invalid_id(
    client: TestClient, route_dependencies: tuple[User, Session], uploads: Mock
) -> None:
    response = client.post("/foodstuff-image-uploads/invalid/complete")

    assert response.status_code == HTTPStatus.UNPROCESSABLE_CONTENT
    uploads.complete.assert_not_called()

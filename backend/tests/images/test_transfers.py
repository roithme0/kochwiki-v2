from io import BytesIO
from unittest.mock import Mock
from uuid import uuid4

import pytest
from PIL import Image
from sqlalchemy.orm import Session

from app.images.models import ImageKind
from app.images.transfers import ImageTransfers, InvalidImage
from app.infrastructure.storage.storage import Storage


def test_empty_image_upload_is_rejected_before_persistence() -> None:
    storage = Mock(spec=Storage)
    storage.read.return_value = b""
    session = Mock(spec=Session)
    transfers = ImageTransfers(storage, kind=ImageKind.FOODSTUFF)

    with pytest.raises(InvalidImage, match="at least 1 byte"):
        transfers.complete(session, uuid4())

    session.add.assert_not_called()
    storage.write.assert_not_called()


def test_valid_image_upload_is_accepted() -> None:
    image = BytesIO()
    Image.new("RGB", (1, 1)).save(image, format="PNG")
    storage = Mock(spec=Storage)
    storage.read.return_value = image.getvalue()
    session = Mock(spec=Session)
    transfers = ImageTransfers(storage, kind=ImageKind.FOODSTUFF)

    result = transfers.complete(session, uuid4())

    assert (result.width, result.height, result.size) == (1, 1, len(image.getvalue()))
    session.add.assert_called_once()
    storage.write.assert_called_once()


def test_non_png_upload_is_rejected_before_persistence() -> None:
    storage = Mock(spec=Storage)
    storage.read.return_value = b"not a PNG"
    session = Mock(spec=Session)
    transfers = ImageTransfers(storage, kind=ImageKind.FOODSTUFF)

    with pytest.raises(InvalidImage):
        transfers.complete(session, uuid4())

    session.add.assert_not_called()
    storage.write.assert_not_called()

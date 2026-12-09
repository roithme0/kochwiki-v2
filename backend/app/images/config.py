from typing import Final, Literal

ImageContentType = Literal["image/png"]

MIN_IMAGE_BYTES: Final = 1
MAX_IMAGE_BYTES: Final = 10 * 1024 * 1024
MIN_IMAGE_SIDE: Final = 1
MAX_IMAGE_SIDE: Final = 4096
IMAGE_CONTENT_TYPE: Final[ImageContentType] = "image/png"
SHA256_HEX_LENGTH: Final = 64

IMAGE_UPLOAD_POLICY: Final = {
    "contentType": IMAGE_CONTENT_TYPE,
    "extension": ".png",
    "minBytes": MIN_IMAGE_BYTES,
    "maxBytes": MAX_IMAGE_BYTES,
}

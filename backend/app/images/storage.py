from typing import assert_never

from app.images.models import ImageKind
from app.infrastructure.storage.config import StorageSettings


def image_bucket(config: StorageSettings, kind: ImageKind) -> str:
    match kind:
        case ImageKind.RECIPE:
            return config.bucket_recipe_images
        case ImageKind.FOODSTUFF:
            return config.bucket_foodstuff_images
        case _:
            assert_never(kind)

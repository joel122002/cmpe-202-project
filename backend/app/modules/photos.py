from functools import lru_cache
from io import BytesIO
import logging
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile
from google.api_core.exceptions import GoogleAPIError, NotFound
from google.auth.exceptions import GoogleAuthError
from google.cloud import storage
from PIL import Image, ImageOps, UnidentifiedImageError

from ..config import get_settings
from ..errors import APIError

MAX_PHOTO_BYTES = 10 * 1024 * 1024
MAX_PHOTO_PIXELS = 20_000_000
logger = logging.getLogger(__name__)


@lru_cache
def bucket():
    return storage.Client().bucket(get_settings().photo_bucket)


def upload(host_id: str, photo: UploadFile) -> str:
    raw = photo.file.read(MAX_PHOTO_BYTES + 1)
    if len(raw) > MAX_PHOTO_BYTES:
        raise APIError(400, "PHOTO_TOO_LARGE", "Each photo must be 10 MiB or smaller")
    try:
        with Image.open(BytesIO(raw)) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"}:
                raise APIError(400, "PHOTO_INVALID", "Upload a JPEG, PNG, or WebP image")
            if image.width * image.height > MAX_PHOTO_PIXELS:
                raise APIError(400, "PHOTO_TOO_LARGE", "Each photo must be 20 megapixels or smaller")
            output = BytesIO()
            ImageOps.exif_transpose(image).convert("RGB").save(output, format="JPEG", quality=90)
            content = output.getvalue()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise APIError(400, "PHOTO_INVALID", "Upload a valid JPEG, PNG, or WebP image") from exc
    if len(content) > MAX_PHOTO_BYTES:
        raise APIError(400, "PHOTO_TOO_LARGE", "Processed photo exceeds 10 MiB; choose a smaller image")
    filename = f"{uuid4()}.jpg"
    object_name = f"{host_id}/{filename}"
    try:
        if get_settings().photo_bucket:
            bucket().blob(object_name).upload_from_string(content, content_type="image/jpeg", if_generation_match=0)
        else:
            target = Path(get_settings().photo_upload_dir) / object_name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    except (GoogleAPIError, GoogleAuthError, OSError) as exc:
        logger.exception("Photo upload failed")
        raise APIError(503, "PHOTO_STORAGE_UNAVAILABLE", "Photo storage is unavailable. Please try again") from exc
    # shortcut: Unattached photos are retained; add orphan cleanup when upload volume warrants it.
    return f"/api/v1/photos/{object_name}"


def read(host_id: UUID, photo_id: UUID) -> bytes:
    object_name = f"{host_id}/{photo_id}.jpg"
    try:
        if get_settings().photo_bucket:
            return bucket().blob(object_name).download_as_bytes()
        return (Path(get_settings().photo_upload_dir) / object_name).read_bytes()
    except (NotFound, FileNotFoundError) as exc:
        raise APIError(404, "PHOTO_NOT_FOUND", "Photo was not found") from exc
    except (GoogleAPIError, GoogleAuthError, OSError) as exc:
        logger.exception("Photo read failed")
        raise APIError(503, "PHOTO_STORAGE_UNAVAILABLE", "Photo storage is unavailable. Please try again") from exc

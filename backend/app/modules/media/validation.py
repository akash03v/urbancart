from __future__ import annotations

import uuid
from io import BytesIO

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.common.errors import error_body
from app.core.config import get_settings

ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
CONTENT_TYPE_BY_FORMAT = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}
MAGIC_SIGNATURES = (
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
)


def _reject(message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=error_body("INVALID_IMAGE", message),
    )


def _detect_magic_type(data: bytes) -> str | None:
    for signature, content_type in MAGIC_SIGNATURES:
        if data.startswith(signature):
            return content_type
    if len(data) >= 12 and data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def new_media_filename(content_type: str) -> str:
    extension = ALLOWED_CONTENT_TYPES[content_type]
    return f"{uuid.uuid4().hex}{extension}"


async def read_validated_image(upload: UploadFile) -> tuple[bytes, str]:
    settings = get_settings()
    declared_type = (upload.content_type or "").split(";")[0].strip().lower()
    if declared_type not in ALLOWED_CONTENT_TYPES:
        raise _reject("Upload a JPEG, PNG or WebP image.")

    data = await upload.read(settings.media_max_bytes + 1)
    if not data:
        raise _reject("The uploaded file is empty.")
    if len(data) > settings.media_max_bytes:
        raise _reject(f"Images must be {settings.media_max_bytes // (1024 * 1024)} MB or smaller.")

    magic_type = _detect_magic_type(data)
    if magic_type is None or magic_type != declared_type:
        raise _reject("The file content is not a valid JPEG, PNG or WebP image.")

    try:
        with Image.open(BytesIO(data)) as image:
            image.verify()
        with Image.open(BytesIO(data)) as image:
            image.load()
            detected = CONTENT_TYPE_BY_FORMAT.get(image.format or "")
            width, height = image.size
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise _reject("The file content is not a valid image.") from exc

    if detected != declared_type:
        raise _reject("The file content does not match the declared image type.")
    if width < 1 or height < 1 or width > 8000 or height > 8000:
        raise _reject("Image dimensions must be between 1 and 8000 pixels.")

    return data, declared_type

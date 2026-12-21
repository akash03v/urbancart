import re

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from app.common.errors import error_body
from app.modules.media.storage import get_storage

router = APIRouter(tags=["media"])
SAFE_FILENAME = re.compile(r"^[a-f0-9]{32}\.(jpg|png|webp)$")
CONTENT_TYPES = {
    "jpg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
}


@router.get("/media/{filename}")
def get_media(filename: str) -> FileResponse:
    if not SAFE_FILENAME.fullmatch(filename):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error_body("NOT_FOUND", "Image not found."),
        )

    storage = get_storage()
    path = storage.resolve(filename)
    if path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error_body("NOT_FOUND", "Image not found."),
        )

    extension = filename.rsplit(".", 1)[1]
    return FileResponse(
        path,
        media_type=CONTENT_TYPES[extension],
        headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"},
    )

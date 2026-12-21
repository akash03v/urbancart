from __future__ import annotations

from pathlib import Path
from typing import Protocol

from app.core.config import get_settings


class StorageBackend(Protocol):
    """Persist uploaded product images outside application code.

    Local disk is used in development. A cloud object-storage backend can
    implement the same methods later without changing admin upload rules.
    """

    def save(self, filename: str, data: bytes) -> str:
        """Store bytes and return the public URL path."""

    def delete(self, public_url: str) -> None:
        """Remove a previously stored object when the URL belongs to this backend."""

    def resolve(self, filename: str) -> Path | None:
        """Return a readable local path, or None when the backend is remote."""


class LocalStorageBackend:
    public_prefix = "/media/"

    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, filename: str, data: bytes) -> str:
        destination = self._safe_path(filename)
        destination.write_bytes(data)
        return f"{self.public_prefix}{filename}"

    def delete(self, public_url: str) -> None:
        filename = self.filename_from_url(public_url)
        if filename is None:
            return
        path = self._safe_path(filename)
        if path.exists() and path.is_file():
            path.unlink()

    def resolve(self, filename: str) -> Path | None:
        path = self._safe_path(filename)
        if path.is_file():
            return path
        return None

    def filename_from_url(self, public_url: str) -> str | None:
        if not public_url.startswith(self.public_prefix):
            return None
        filename = public_url.removeprefix(self.public_prefix)
        if "/" in filename or "\\" in filename or filename in {"", ".", ".."}:
            return None
        return filename

    def _safe_path(self, filename: str) -> Path:
        if Path(filename).name != filename:
            raise ValueError("Unsafe media filename.")
        path = (self.root / filename).resolve()
        if path.parent != self.root.resolve():
            raise ValueError("Unsafe media path.")
        return path


def get_storage() -> StorageBackend:
    settings = get_settings()
    backend = settings.media_backend.strip().lower() or "local"
    if backend != "local":
        raise RuntimeError(
            "Only local media storage is configured. Set MEDIA_BACKEND=local until a cloud backend is added."
        )
    return LocalStorageBackend(settings.resolved_media_root)

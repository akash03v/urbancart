"""Download the curated catalogue photographs.

Each file is mapped to one product after visual inspection. The script is
safe to re-run and does not assign photographs at random. Existing local
JPEGs are kept so a network refresh cannot replace a verified file.

Usage:
    python -m app.cli.fetch_catalog_images
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from app.modules.catalog.photography import PHOTOGRAPHY

ROOT = Path(__file__).resolve().parents[3]
CATALOG_DIR = ROOT / "frontend" / "public" / "catalog"
MANIFEST_PATH = ROOT / "docs" / "catalog_image_manifest.json"


def _curl(url: str) -> bytes:
    return subprocess.check_output(
        ["curl", "-sSL", "--max-time", "40", "-A", "Mozilla/5.0 UrbanCartCatalogue/1.0", url]
    )


def _valid_jpeg(path: Path) -> bool:
    if not path.exists():
        return False
    data = path.read_bytes()
    return len(data) >= 8000 and data[:3] == b"\xff\xd8\xff"


def download(url: str, dest: Path) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if _valid_jpeg(dest):
        return True
    try:
        data = _curl(url)
    except subprocess.CalledProcessError:
        return False
    if len(data) < 8000 or data[:3] != b"\xff\xd8\xff":
        return False
    dest.write_bytes(data)
    return True


def main() -> int:
    manifest: dict[str, list[dict]] = {}
    missing: list[str] = []
    for slug, photo in PHOTOGRAPHY.items():
        entries: list[dict] = []
        for index, image in enumerate(photo["images"], start=1):
            dest = CATALOG_DIR / f"{slug}-{index}.jpg"
            if not download(image["url"], dest):
                missing.append(f"{slug}-{index}")
                continue
            entries.append(
                {
                    "file": dest.name,
                    "color": photo["color"],
                    "view_kind": image["view_kind"],
                    "alt_text": image["alt_text"],
                    "source": image["source"],
                    "id": image["id"],
                    "url": image["url"],
                }
            )
        manifest[slug] = entries

    MANIFEST_PATH.write_text(json.dumps({"products": manifest}, indent=2) + "\n")
    if missing:
        print("Missing photographs: " + ", ".join(missing))
        return 1
    print(f"Recorded curated photographs for {len(manifest)} products.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

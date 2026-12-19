"""Seed the UrbanCart catalogue without duplicating existing rows.

Usage:
    python -m app.cli.seed_catalog
"""

from __future__ import annotations

from app.core.database import SessionLocal
from app.modules.catalog.seed import seed_catalog


def main() -> int:
    db = SessionLocal()
    try:
        summary = seed_catalog(db)
    finally:
        db.close()
    print(
        "Catalogue seed complete: "
        f"{summary['categories']} categories, "
        f"{summary['products']} products "
        f"({summary['active_products']} active)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

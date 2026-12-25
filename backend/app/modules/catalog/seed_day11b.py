"""Day 11B catalogue additions published only when photography matches."""

from __future__ import annotations

from app.modules.catalog.seed_data import CLOTHING_SIZES, _product

DAY11B_PRODUCTS: list[dict] = [
    _product(
        name="Meadow Wide-Leg Trousers",
        slug="meadow-wide-leg-trousers",
        brand="Meadow",
        category="womens-trousers",
        description="Beige wide-leg trousers with a high waist and a relaxed drape. The photograph also shows a coordinating blazer that is not part of this product.",
        price_paise=249900,
        compare_at=299900,
        colors=["Beige"],
        sizes=CLOTHING_SIZES,
        featured=True,
        new_arrival=True,
        style="smart",
        sku_prefix="MEADOWWIDE",
    ),
    _product(
        name="Sand Wide-Leg Trousers",
        slug="sand-wide-leg-trousers",
        brand="Sand",
        category="womens-trousers",
        description="Sand wide-leg trousers with a high waist and a flowing hem.",
        price_paise=229900,
        compare_at=None,
        colors=["Sand"],
        sizes=CLOTHING_SIZES,
        new_arrival=True,
        style="casual",
        sku_prefix="SANDWIDE",
    ),
    _product(
        name="Lumen Rose Tapered Trousers",
        slug="lumen-rose-tapered-trousers",
        brand="Lumen",
        category="womens-trousers",
        description="Rose tapered trousers with an elasticated waist, patch pockets and gathered ankles.",
        price_paise=199900,
        compare_at=249900,
        colors=["Rose"],
        sizes=CLOTHING_SIZES,
        featured=True,
        style="casual",
        sku_prefix="LUMENROSE",
    ),
]

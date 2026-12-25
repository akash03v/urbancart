from copy import deepcopy

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.catalog.models import Category, Product, ProductImage, ProductVariant
from app.modules.catalog.photography import PHOTOGRAPHY
from app.modules.catalog.seed_data import CATEGORIES, PRODUCTS, _variants
from app.modules.catalog.seed_day11 import DAY11_PRODUCTS
from app.modules.catalog.seed_day11b import DAY11B_PRODUCTS
from app.modules.catalog.seed_extra import EXTRA_PRODUCTS

ALL_PRODUCTS = [*PRODUCTS, *EXTRA_PRODUCTS, *DAY11_PRODUCTS, *DAY11B_PRODUCTS]


def prepare_product(payload: dict) -> dict:
    """Publish only products with curated photography, in one fixed colour."""
    item = deepcopy(payload)
    photo = PHOTOGRAPHY.get(item["slug"])
    if item["status"] != "active":
        return item
    if photo is None:
        item["status"] = "draft"
        return item

    color = photo["color"]
    sizes: list[str] = []
    for variant in item["variants"]:
        if variant["size"] not in sizes:
            sizes.append(variant["size"])
    sample = item["variants"][0]
    prefix = sample["sku"].rsplit("-", 2)[0]
    unavailable = {(color, size) for size in photo.get("out_of_stock_sizes", set())}
    stock = next((variant["stock_quantity"] for variant in item["variants"] if variant["stock_quantity"] > 0), 8)
    item["variants"] = _variants(
        prefix,
        [color],
        sizes,
        sample["price_paise"],
        sample["compare_at_price_paise"],
        stock,
        unavailable,
    )
    item["images"] = [
        {
            "url": f"/catalog/{item['slug']}-{index + 1}.jpg",
            "alt_text": image["alt_text"][:160],
            "sort_order": index,
            "is_primary": index == 0,
            "color": color,
            "view_kind": image["view_kind"],
        }
        for index, image in enumerate(photo["images"])
    ]
    return item


def prepared_products() -> list[dict]:
    return [prepare_product(payload) for payload in ALL_PRODUCTS]


def _upsert_category(db: Session, payload: dict, parents: dict[str, Category]) -> Category:
    category = db.scalar(select(Category).where(Category.slug == payload["slug"]))
    parent = parents.get(payload["parent"]) if payload["parent"] else None
    if category is None:
        category = Category(slug=payload["slug"])
        db.add(category)
    category.name = payload["name"]
    category.description = payload["description"]
    category.sort_order = payload["sort_order"]
    category.parent_id = parent.id if parent else None
    category.is_active = True
    category.size_system = payload.get("size_system", "clothing")
    db.flush()
    return category


def _upsert_product(db: Session, payload: dict, categories: dict[str, Category]) -> Product:
    product = db.scalar(select(Product).where(Product.slug == payload["slug"]))
    if product is None:
        product = Product(slug=payload["slug"])
        db.add(product)
    product.category_id = categories[payload["category"]].id
    product.name = payload["name"]
    product.description = payload["description"]
    product.brand = payload["brand"]
    product.status = payload["status"]
    product.is_featured = payload["is_featured"]
    product.is_new_arrival = payload["is_new_arrival"]
    product.style = payload.get("style")
    db.flush()

    existing_images = {
        image.sort_order: image
        for image in db.scalars(select(ProductImage).where(ProductImage.product_id == product.id))
    }
    keep_orders = {image_payload["sort_order"] for image_payload in payload["images"]}
    for image_payload in payload["images"]:
        image = existing_images.get(image_payload["sort_order"])
        if image is None:
            image = ProductImage(product_id=product.id, sort_order=image_payload["sort_order"])
            db.add(image)
        image.url = image_payload["url"]
        image.alt_text = image_payload["alt_text"]
        image.is_primary = image_payload["is_primary"]
        image.color = image_payload.get("color")
        image.view_kind = image_payload.get("view_kind", "front")
    for sort_order, image in existing_images.items():
        if sort_order not in keep_orders:
            db.delete(image)

    existing_variants = {
        variant.sku: variant
        for variant in db.scalars(select(ProductVariant).where(ProductVariant.product_id == product.id))
    }
    keep_skus = {variant_payload["sku"] for variant_payload in payload["variants"]}
    for variant_payload in payload["variants"]:
        variant = existing_variants.get(variant_payload["sku"])
        if variant is None:
            variant = db.scalar(select(ProductVariant).where(ProductVariant.sku == variant_payload["sku"]))
        created = variant is None
        if created:
            variant = ProductVariant(sku=variant_payload["sku"], product_id=product.id)
            db.add(variant)
        variant.product_id = product.id
        variant.color = variant_payload["color"]
        variant.color_hex = variant_payload.get("color_hex")
        variant.size = variant_payload["size"]
        variant.price_paise = variant_payload["price_paise"]
        variant.compare_at_price_paise = variant_payload["compare_at_price_paise"]
        if created:
            variant.stock_quantity = variant_payload["stock_quantity"]
            variant.reserved_quantity = 0
        elif getattr(variant, "reserved_quantity", None) is None:
            variant.reserved_quantity = 0
        variant.is_active = True
    for sku, variant in existing_variants.items():
        if sku not in keep_skus:
            variant.is_active = False
    db.flush()
    return product


def seed_catalog(db: Session) -> dict[str, int]:
    parents: dict[str, Category] = {}
    for payload in CATEGORIES:
        if payload["parent"] is None:
            parents[payload["slug"]] = _upsert_category(db, payload, parents)
    categories = dict(parents)
    for payload in CATEGORIES:
        if payload["parent"] is not None:
            categories[payload["slug"]] = _upsert_category(db, payload, parents)

    products = prepared_products()
    for payload in products:
        _upsert_product(db, payload, categories)

    db.commit()
    return {
        "categories": len(CATEGORIES),
        "products": len(products),
        "active_products": sum(1 for product in products if product["status"] == "active"),
    }

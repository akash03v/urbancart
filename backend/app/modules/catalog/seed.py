from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.catalog.models import Category, Product, ProductImage, ProductVariant
from app.modules.catalog.seed_data import CATEGORIES, PRODUCTS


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
    db.flush()

    existing_images = {
        image.sort_order: image
        for image in db.scalars(select(ProductImage).where(ProductImage.product_id == product.id))
    }
    for image_payload in payload["images"]:
        image = existing_images.get(image_payload["sort_order"])
        if image is None:
            image = ProductImage(product_id=product.id, sort_order=image_payload["sort_order"])
            db.add(image)
        image.url = image_payload["url"]
        image.alt_text = image_payload["alt_text"]
        image.is_primary = image_payload["is_primary"]

    existing_variants = {
        variant.sku: variant
        for variant in db.scalars(select(ProductVariant).where(ProductVariant.product_id == product.id))
    }
    for variant_payload in payload["variants"]:
        variant = existing_variants.get(variant_payload["sku"])
        if variant is None:
            variant = db.scalar(select(ProductVariant).where(ProductVariant.sku == variant_payload["sku"]))
        if variant is None:
            variant = ProductVariant(sku=variant_payload["sku"], product_id=product.id)
            db.add(variant)
        variant.product_id = product.id
        variant.color = variant_payload["color"]
        variant.size = variant_payload["size"]
        variant.price_paise = variant_payload["price_paise"]
        variant.compare_at_price_paise = variant_payload["compare_at_price_paise"]
        variant.stock_quantity = variant_payload["stock_quantity"]
        variant.is_active = True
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

    for payload in PRODUCTS:
        _upsert_product(db, payload, categories)

    db.commit()
    return {
        "categories": len(CATEGORIES),
        "products": len(PRODUCTS),
        "active_products": sum(1 for product in PRODUCTS if product["status"] == "active"),
    }

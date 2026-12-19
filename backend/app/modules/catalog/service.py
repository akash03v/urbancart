from fastapi import HTTPException, status
from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.common.errors import error_body
from app.modules.catalog.models import Category, Product, ProductVariant
from app.modules.catalog.schemas import (
    CategoryNode,
    ProductDetail,
    ProductImagePublic,
    ProductListItem,
    ProductListResponse,
    ProductVariantPublic,
)

ALLOWED_SORTS = {"newest", "price_asc", "price_desc", "name_asc"}


def _not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=error_body("PRODUCT_NOT_FOUND", "Product not found."),
    )


def _category_error(message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=error_body("INVALID_CATALOG_QUERY", message),
    )


def list_categories(db: Session) -> list[CategoryNode]:
    categories = db.scalars(
        select(Category).where(Category.is_active.is_(True)).order_by(Category.sort_order, Category.name)
    ).all()
    nodes = {
        category.id: CategoryNode(
            id=category.id,
            name=category.name,
            slug=category.slug,
            description=category.description,
            children=[],
        )
        for category in categories
    }
    roots: list[CategoryNode] = []
    for category in categories:
        node = nodes[category.id]
        if category.parent_id and category.parent_id in nodes:
            nodes[category.parent_id].children.append(node)
        elif category.parent_id is None:
            roots.append(node)
    return roots


def _active_variant_stats() -> Select:
    return (
        select(
            ProductVariant.product_id.label("product_id"),
            func.min(ProductVariant.price_paise).label("min_price_paise"),
            func.bool_or(ProductVariant.stock_quantity > 0).label("in_stock"),
        )
        .where(ProductVariant.is_active.is_(True))
        .group_by(ProductVariant.product_id)
        .subquery()
    )


def _category_ids_for_slug(db: Session, slug: str) -> list:
    category = db.scalar(select(Category).where(Category.slug == slug, Category.is_active.is_(True)))
    if category is None:
        return []
    child_ids = db.scalars(
        select(Category.id).where(Category.parent_id == category.id, Category.is_active.is_(True))
    ).all()
    return [category.id, *child_ids]


def _primary_image_url(product: Product) -> str | None:
    if not product.images:
        return None
    primary = next((image for image in product.images if image.is_primary), None)
    return (primary or product.images[0]).url


def _compare_at_for_min_price(product: Product, min_price_paise: int) -> int | None:
    matching = [
        variant
        for variant in product.variants
        if variant.is_active and variant.price_paise == min_price_paise
    ]
    compare_values = [variant.compare_at_price_paise for variant in matching if variant.compare_at_price_paise]
    return min(compare_values) if compare_values else None


def _price_pair(price_paise: int, compare_at_price_paise: int | None) -> tuple[int, int | None]:
    if compare_at_price_paise and compare_at_price_paise > price_paise:
        return compare_at_price_paise, price_paise
    return price_paise, None


def list_products(
    db: Session,
    *,
    q: str | None,
    category: str | None,
    size: str | None,
    color: str | None,
    min_price_paise: int | None,
    max_price_paise: int | None,
    in_stock: bool | None,
    featured: bool | None,
    new_arrival: bool | None,
    sort: str,
    page: int,
    page_size: int,
) -> ProductListResponse:
    if sort not in ALLOWED_SORTS:
        raise _category_error("sort must be newest, price_asc, price_desc or name_asc.")
    if min_price_paise is not None and max_price_paise is not None and min_price_paise > max_price_paise:
        raise _category_error("min_price_paise cannot be greater than max_price_paise.")

    stats = _active_variant_stats()
    filters = [Product.status == "active"]

    if q:
        pattern = f"%{q.strip()}%"
        filters.append(
            or_(
                Product.name.ilike(pattern),
                Product.brand.ilike(pattern),
                Product.description.ilike(pattern),
            )
        )
    if category:
        category_ids = _category_ids_for_slug(db, category)
        if not category_ids:
            return ProductListResponse(items=[], page=page, page_size=page_size, total=0)
        filters.append(Product.category_id.in_(category_ids))
    if featured is not None:
        filters.append(Product.is_featured.is_(featured))
    if new_arrival is not None:
        filters.append(Product.is_new_arrival.is_(new_arrival))
    if min_price_paise is not None:
        filters.append(stats.c.min_price_paise >= min_price_paise)
    if max_price_paise is not None:
        filters.append(stats.c.min_price_paise <= max_price_paise)
    if in_stock is True:
        filters.append(stats.c.in_stock.is_(True))
    if in_stock is False:
        filters.append(stats.c.in_stock.is_(False))

    variant_filters = [ProductVariant.product_id == Product.id, ProductVariant.is_active.is_(True)]
    if size:
        variant_filters.append(ProductVariant.size == size)
    if color:
        variant_filters.append(ProductVariant.color == color)
    if size or color:
        filters.append(select(ProductVariant.id).where(and_(*variant_filters)).exists())

    base = (
        select(Product, stats.c.min_price_paise, stats.c.in_stock)
        .join(stats, stats.c.product_id == Product.id)
        .where(*filters)
    )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0

    if sort == "price_asc":
        base = base.order_by(stats.c.min_price_paise.asc(), Product.name.asc())
    elif sort == "price_desc":
        base = base.order_by(stats.c.min_price_paise.desc(), Product.name.asc())
    elif sort == "name_asc":
        base = base.order_by(Product.name.asc())
    else:
        base = base.order_by(Product.created_at.desc(), Product.name.asc())

    rows = db.execute(
        base.options(selectinload(Product.images), selectinload(Product.variants), selectinload(Product.category))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items: list[ProductListItem] = []
    for product, min_price, stocked in rows:
        compare_at = _compare_at_for_min_price(product, min_price)
        regular, discounted = _price_pair(min_price, compare_at)
        items.append(
            ProductListItem(
                id=product.id,
                name=product.name,
                slug=product.slug,
                brand=product.brand,
                category_slug=product.category.slug,
                primary_image_url=_primary_image_url(product),
                min_price_paise=min_price,
                compare_at_price_paise=compare_at,
                regular_price_paise=regular,
                discounted_price_paise=discounted,
                in_stock=bool(stocked),
                is_featured=product.is_featured,
                is_new_arrival=product.is_new_arrival,
            )
        )
    return ProductListResponse(items=items, page=page, page_size=page_size, total=total)


def get_product_by_slug(db: Session, slug: str) -> ProductDetail:
    product = db.scalar(
        select(Product)
        .options(
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.category),
        )
        .where(Product.slug == slug, Product.status == "active")
    )
    if product is None:
        raise _not_found()

    variants = [variant for variant in product.variants if variant.is_active]
    if not variants:
        raise _not_found()

    min_price = min(variant.price_paise for variant in variants)
    compare_at = _compare_at_for_min_price(product, min_price)
    category = product.category
    return ProductDetail(
        id=product.id,
        name=product.name,
        slug=product.slug,
        description=product.description,
        brand=product.brand,
        status=product.status,
        is_featured=product.is_featured,
        is_new_arrival=product.is_new_arrival,
        category=CategoryNode(
            id=category.id,
            name=category.name,
            slug=category.slug,
            description=category.description,
            children=[],
        ),
        images=[ProductImagePublic.model_validate(image) for image in product.images],
        variants=[
            ProductVariantPublic(
                id=variant.id,
                sku=variant.sku,
                color=variant.color,
                size=variant.size,
                price_paise=variant.price_paise,
                compare_at_price_paise=variant.compare_at_price_paise,
                regular_price_paise=_price_pair(variant.price_paise, variant.compare_at_price_paise)[0],
                discounted_price_paise=_price_pair(variant.price_paise, variant.compare_at_price_paise)[1],
                stock_quantity=variant.stock_quantity,
                in_stock=variant.stock_quantity > 0,
            )
            for variant in variants
        ],
        min_price_paise=min_price,
        compare_at_price_paise=compare_at,
        in_stock=any(variant.stock_quantity > 0 for variant in variants),
    )

from fastapi import HTTPException, status
from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.common.errors import error_body
from app.modules.catalog.models import Category, Product, ProductVariant
from app.modules.inventory.availability import available_quantity
from app.modules.catalog.schemas import (
    CatalogFiltersResponse,
    CategoryNode,
    ProductDetail,
    ProductImagePublic,
    ProductListItem,
    ProductListResponse,
    ProductVariantPublic,
    RelatedProductsResponse,
    SizeGroup,
)

ALLOWED_SORTS = {"newest", "price_asc", "price_desc", "name_asc"}
SIZE_RANK = {"S": 0, "M": 1, "L": 2, "XL": 3, "One Size": 100}
SIZE_SYSTEM_LABELS = {
    "clothing": "Clothing",
    "waist": "Waist",
    "footwear": "Footwear",
    "belt": "Belt",
    "one_size": "One size",
}
SIZE_SYSTEM_ORDER = ["clothing", "waist", "footwear", "belt", "one_size"]


def _size_sort_key(size: str) -> tuple[int, int | str]:
    if size in SIZE_RANK:
        return (0, SIZE_RANK[size])
    if size.isdigit():
        return (1, int(size))
    return (2, size)


def _classify_size(size: str, category_system: str | None) -> str:
    if size == "One Size":
        return "one_size"
    if size in SIZE_RANK:
        return "clothing"
    if category_system in SIZE_SYSTEM_LABELS:
        return category_system
    return "clothing"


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


def _category_scope_ids(db: Session, category: str | None) -> list | None:
    if not category:
        return None
    category_ids = _category_ids_for_slug(db, category)
    return category_ids


def list_filters(db: Session, category: str | None = None) -> CatalogFiltersResponse:
    category_ids = _category_scope_ids(db, category)
    if category and not category_ids:
        return CatalogFiltersResponse(
            sizes=[],
            size_groups=[],
            colors=[],
            min_price_paise=0,
            max_price_paise=0,
            category=category,
        )

    variant_scope = [
        Product.status == "active",
        ProductVariant.is_active.is_(True),
    ]
    if category_ids is not None:
        variant_scope.append(Product.category_id.in_(category_ids))

    size_rows = db.execute(
        select(ProductVariant.size, Category.size_system)
        .join(Product, Product.id == ProductVariant.product_id)
        .join(Category, Category.id == Product.category_id)
        .where(*variant_scope, ProductVariant.size.is_not(None))
        .distinct()
    ).all()
    grouped: dict[str, set[str]] = {system: set() for system in SIZE_SYSTEM_ORDER}
    for size, system in size_rows:
        if size:
            grouped.setdefault(_classify_size(size, system), set()).add(size)
    size_groups = [
        SizeGroup(system=system, label=SIZE_SYSTEM_LABELS[system], sizes=sorted(grouped[system], key=_size_sort_key))
        for system in SIZE_SYSTEM_ORDER
        if grouped.get(system)
    ]
    sizes = sorted({size for group in size_groups for size in group.sizes}, key=_size_sort_key)
    colors = [
        color
        for color in db.scalars(
            select(ProductVariant.color)
            .join(Product, Product.id == ProductVariant.product_id)
            .where(*variant_scope, ProductVariant.color.is_not(None))
            .distinct()
            .order_by(ProductVariant.color)
        ).all()
        if color
    ]
    price_row = db.execute(
        select(func.min(ProductVariant.price_paise), func.max(ProductVariant.price_paise))
        .join(Product, Product.id == ProductVariant.product_id)
        .where(*variant_scope)
    ).one()
    return CatalogFiltersResponse(
        sizes=sizes,
        size_groups=size_groups,
        colors=colors,
        min_price_paise=price_row[0] or 0,
        max_price_paise=price_row[1] or 0,
        category=category,
    )


def list_categories(db: Session) -> list[CategoryNode]:
    categories = db.scalars(
        select(Category).where(Category.is_active.is_(True)).order_by(Category.sort_order, Category.name)
    ).all()
    counts = dict(
        db.execute(
            select(Product.category_id, func.count(Product.id))
            .where(Product.status == "active")
            .group_by(Product.category_id)
        ).all()
    )
    nodes = {
        category.id: CategoryNode(
            id=category.id,
            name=category.name,
            slug=category.slug,
            description=category.description,
            size_system=category.size_system,
            product_count=int(counts.get(category.id, 0)),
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

    def rollup(node: CategoryNode) -> int:
        total = node.product_count + sum(rollup(child) for child in node.children)
        node.product_count = total
        return total

    for root in roots:
        rollup(root)
    return roots


def _active_variant_stats() -> Select:
    return (
        select(
            ProductVariant.product_id.label("product_id"),
            func.min(ProductVariant.price_paise).label("min_price_paise"),
            func.bool_or((ProductVariant.stock_quantity - ProductVariant.reserved_quantity) > 0).label("in_stock"),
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
    size_system: str | None,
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
    if size_system and size_system not in SIZE_SYSTEM_LABELS:
        raise _category_error("size_system must be clothing, waist, footwear, belt or one_size.")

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
    if size_system:
        filters.append(Product.category.has(Category.size_system == size_system))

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
    from app.modules.reviews.service import rating_summary

    average_rating, rating_count, rating_distribution = rating_summary(db, product.id)
    return ProductDetail(
        id=product.id,
        name=product.name,
        slug=product.slug,
        description=product.description,
        brand=product.brand,
        status=product.status,
        style=product.style,
        is_featured=product.is_featured,
        is_new_arrival=product.is_new_arrival,
        category=CategoryNode(
            id=category.id,
            name=category.name,
            slug=category.slug,
            description=category.description,
            size_system=category.size_system,
            children=[],
        ),
        images=[ProductImagePublic.model_validate(image) for image in product.images],
        variants=[
            ProductVariantPublic(
                id=variant.id,
                sku=variant.sku,
                color=variant.color,
                color_hex=variant.color_hex,
                size=variant.size,
                price_paise=variant.price_paise,
                compare_at_price_paise=variant.compare_at_price_paise,
                regular_price_paise=_price_pair(variant.price_paise, variant.compare_at_price_paise)[0],
                discounted_price_paise=_price_pair(variant.price_paise, variant.compare_at_price_paise)[1],
                stock_quantity=available_quantity(variant),
                in_stock=available_quantity(variant) > 0,
            )
            for variant in variants
        ],
        min_price_paise=min_price,
        compare_at_price_paise=compare_at,
        in_stock=any(available_quantity(variant) > 0 for variant in variants),
        average_rating=average_rating,
        rating_count=rating_count,
        rating_distribution=rating_distribution,
    )


def _list_item_from_product(product: Product, min_price: int, stocked: bool) -> ProductListItem:
    compare_at = _compare_at_for_min_price(product, min_price)
    regular, discounted = _price_pair(min_price, compare_at)
    return ProductListItem(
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


def list_related_products(db: Session, slug: str, limit: int = 8) -> RelatedProductsResponse:
    product = db.scalar(
        select(Product)
        .options(selectinload(Product.category), selectinload(Product.variants))
        .where(Product.slug == slug, Product.status == "active")
    )
    if product is None:
        raise _not_found()

    stats = _active_variant_stats()
    current_price = min((variant.price_paise for variant in product.variants if variant.is_active), default=0)
    parent_id = product.category.parent_id
    candidates = db.execute(
        select(Product, stats.c.min_price_paise, stats.c.in_stock)
        .join(stats, stats.c.product_id == Product.id)
        .options(selectinload(Product.images), selectinload(Product.variants), selectinload(Product.category))
        .where(Product.status == "active", Product.id != product.id)
    ).all()

    scored: list[tuple[int, int, ProductListItem]] = []
    for candidate, min_price, stocked in candidates:
        score = 0
        same_family = False
        if candidate.category_id == product.category_id:
            score += 50
            same_family = True
        elif parent_id and candidate.category.parent_id == parent_id:
            score += 30
            same_family = True
        elif candidate.category.parent_id == product.category_id or candidate.category_id == parent_id:
            score += 20
            same_family = True
        if candidate.brand == product.brand:
            score += 15
        if same_family or candidate.brand == product.brand:
            if product.style and candidate.style == product.style:
                score += 8
            if current_price and min_price:
                delta = abs(min_price - current_price) / current_price
                if delta <= 0.25:
                    score += 6
                elif delta <= 0.5:
                    score += 3
            if candidate.is_featured:
                score += 2
        scored.append((score, min_price, _list_item_from_product(candidate, min_price, bool(stocked))))

    scored.sort(key=lambda row: (-row[0], row[1], row[2].name))
    capped = max(4, min(limit, 8))
    relevant = [row[2] for row in scored if row[0] > 0]
    items = relevant[:capped]
    if len(items) < 4:
        extras = [row[2] for row in scored if row[2].slug not in {item.slug for item in items}]
        items.extend(extras[: 4 - len(items)])
    return RelatedProductsResponse(items=items[:8])

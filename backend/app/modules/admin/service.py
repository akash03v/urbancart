from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import Select, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.common.errors import error_body
from app.core.config import get_settings
from app.modules.admin.schemas import (
    AdminCategory,
    AdminCategoryListResponse,
    AdminProductDetail,
    AdminProductImage,
    AdminProductListItem,
    AdminProductListResponse,
    AdminProductWrite,
    AdminVariant,
    CategoryUpdate,
    CategoryWrite,
    DashboardSummary,
    ImageOrderUpdate,
    ImageUpdate,
    InventoryItem,
    InventoryListResponse,
)
from app.modules.catalog.models import Category, Product, ProductImage, ProductVariant
from app.modules.media.storage import get_storage
from app.modules.media.validation import new_media_filename, read_validated_image

MAX_PRODUCT_IMAGES = 8


def _error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def _not_found(message: str = "Resource not found.") -> HTTPException:
    return _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", message)


def _conflict(code: str, message: str) -> HTTPException:
    return _error(status.HTTP_409_CONFLICT, code, message)


def _bad_request(code: str, message: str) -> HTTPException:
    return _error(status.HTTP_400_BAD_REQUEST, code, message)


def _selling_prices(regular_price_paise: int, sale_price_paise: int | None) -> tuple[int, int | None]:
    if sale_price_paise is None:
        return regular_price_paise, None
    if sale_price_paise >= regular_price_paise:
        raise _bad_request("INVALID_PRICE", "Sale price must be lower than the regular price.")
    return sale_price_paise, regular_price_paise


def _price_pair_from_variant(variant: ProductVariant) -> tuple[int, int | None]:
    if variant.compare_at_price_paise and variant.compare_at_price_paise > variant.price_paise:
        return variant.compare_at_price_paise, variant.price_paise
    return variant.price_paise, None


def _active_variants(product: Product) -> list[ProductVariant]:
    return [variant for variant in product.variants if variant.is_active]


def _product_query() -> Select[tuple[Product]]:
    return select(Product).options(
        selectinload(Product.category),
        selectinload(Product.images),
        selectinload(Product.variants),
    )


def get_dashboard_summary(db: Session) -> DashboardSummary:
    threshold = get_settings().low_stock_threshold
    total_products = db.scalar(select(func.count()).select_from(Product)) or 0
    active_products = db.scalar(select(func.count()).select_from(Product).where(Product.status == "active")) or 0
    draft_products = db.scalar(select(func.count()).select_from(Product).where(Product.status == "draft")) or 0
    archived_products = db.scalar(select(func.count()).select_from(Product).where(Product.status == "archived")) or 0
    total_categories = db.scalar(select(func.count()).select_from(Category)) or 0
    active_categories = db.scalar(select(func.count()).select_from(Category).where(Category.is_active.is_(True))) or 0

    in_stock_ids = select(ProductVariant.product_id).where(
        ProductVariant.is_active.is_(True),
        ProductVariant.stock_quantity > 0,
    )
    in_stock_products = db.scalar(select(func.count()).select_from(Product).where(Product.id.in_(in_stock_ids))) or 0
    low_stock_ids = select(ProductVariant.product_id).where(
        ProductVariant.is_active.is_(True),
        ProductVariant.stock_quantity <= threshold,
    )
    low_stock_products = db.scalar(select(func.count()).select_from(Product).where(Product.id.in_(low_stock_ids))) or 0

    return DashboardSummary(
        total_products=total_products,
        active_products=active_products,
        draft_products=draft_products,
        archived_products=archived_products,
        total_categories=total_categories,
        active_categories=active_categories,
        in_stock_products=in_stock_products,
        out_of_stock_products=max(total_products - in_stock_products, 0),
        low_stock_products=low_stock_products,
        low_stock_threshold=threshold,
    )


def list_admin_categories(db: Session) -> AdminCategoryListResponse:
    categories = list(db.scalars(select(Category).order_by(Category.sort_order, Category.name)).all())
    product_counts = dict(
        db.execute(select(Product.category_id, func.count()).group_by(Product.category_id)).all()
    )
    child_counts = dict(
        db.execute(
            select(Category.parent_id, func.count()).where(Category.parent_id.is_not(None)).group_by(Category.parent_id)
        ).all()
    )
    return AdminCategoryListResponse(
        items=[
            AdminCategory(
                id=category.id,
                parent_id=category.parent_id,
                name=category.name,
                slug=category.slug,
                description=category.description,
                is_active=category.is_active,
                sort_order=category.sort_order,
                size_system=category.size_system,
                product_count=int(product_counts.get(category.id, 0)),
                child_count=int(child_counts.get(category.id, 0)),
            )
            for category in categories
        ]
    )


def _get_category(db: Session, category_id: UUID) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise _not_found("Category not found.")
    return category


def _assert_unique_category_slug(db: Session, slug: str, exclude_id: UUID | None = None) -> None:
    query = select(Category.id).where(Category.slug == slug)
    if exclude_id is not None:
        query = query.where(Category.id != exclude_id)
    if db.scalar(query) is not None:
        raise _conflict("SLUG_TAKEN", "That category slug is already in use.")


def _would_create_cycle(db: Session, category_id: UUID, parent_id: UUID | None) -> bool:
    current = parent_id
    seen: set[UUID] = set()
    while current is not None:
        if current == category_id or current in seen:
            return True
        seen.add(current)
        parent = db.get(Category, current)
        if parent is None:
            raise _bad_request("INVALID_CATEGORY", "Parent category not found.")
        current = parent.parent_id
    return False


def _validate_parent(db: Session, parent_id: UUID | None, category_id: UUID | None = None) -> Category | None:
    if parent_id is None:
        return None
    parent = db.get(Category, parent_id)
    if parent is None:
        raise _bad_request("INVALID_CATEGORY", "Parent category not found.")
    if category_id is not None and (parent_id == category_id or _would_create_cycle(db, category_id, parent_id)):
        raise _bad_request("CIRCULAR_CATEGORY", "A category cannot be nested under itself or one of its children.")
    return parent


def create_category(db: Session, payload: CategoryWrite) -> AdminCategory:
    _assert_unique_category_slug(db, payload.slug)
    _validate_parent(db, payload.parent_id)
    category = Category(
        name=payload.name,
        slug=payload.slug,
        description=payload.description,
        parent_id=payload.parent_id,
        is_active=payload.is_active,
        sort_order=payload.sort_order,
        size_system=payload.size_system,
    )
    db.add(category)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict("SLUG_TAKEN", "That category slug is already in use.") from exc
    db.refresh(category)
    return next(item for item in list_admin_categories(db).items if item.id == category.id)


def update_category(db: Session, category_id: UUID, payload: CategoryUpdate) -> AdminCategory:
    category = _get_category(db, category_id)
    data = payload.model_dump(exclude_unset=True)
    if "slug" in data:
        _assert_unique_category_slug(db, data["slug"], exclude_id=category.id)
        category.slug = data["slug"]
    if "name" in data:
        category.name = data["name"]
    if "description" in data:
        description = data["description"]
        category.description = description.strip() if isinstance(description, str) and description.strip() else None
    if "parent_id" in data:
        _validate_parent(db, data["parent_id"], category_id=category.id)
        category.parent_id = data["parent_id"]
    if "is_active" in data:
        category.is_active = data["is_active"]
    if "sort_order" in data:
        category.sort_order = data["sort_order"]
    if "size_system" in data:
        category.size_system = data["size_system"]
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict("SLUG_TAKEN", "That category slug is already in use.") from exc
    return next(item for item in list_admin_categories(db).items if item.id == category.id)


def delete_category(db: Session, category_id: UUID) -> None:
    category = _get_category(db, category_id)
    product_count = db.scalar(select(func.count()).select_from(Product).where(Product.category_id == category.id)) or 0
    child_count = db.scalar(select(func.count()).select_from(Category).where(Category.parent_id == category.id)) or 0
    if product_count or child_count:
        raise _conflict(
            "CATEGORY_IN_USE",
            "This category still has products or subcategories. Deactivate it instead of deleting it.",
        )
    db.delete(category)
    db.commit()


def _assert_unique_product_slug(db: Session, slug: str, exclude_id: UUID | None = None) -> None:
    query = select(Product.id).where(Product.slug == slug)
    if exclude_id is not None:
        query = query.where(Product.id != exclude_id)
    if db.scalar(query) is not None:
        raise _conflict("SLUG_TAKEN", "That product slug is already in use.")


def _assert_unique_skus(db: Session, skus: list[str], exclude_variant_ids: set[UUID] | None = None) -> None:
    if len(skus) != len(set(skus)):
        raise _conflict("SKU_TAKEN", "Each size needs a unique SKU.")
    query = select(ProductVariant.sku).where(ProductVariant.sku.in_(skus))
    if exclude_variant_ids:
        query = query.where(ProductVariant.id.not_in(exclude_variant_ids))
    existing = db.scalar(query)
    if existing:
        raise _conflict("SKU_TAKEN", f"SKU {existing} is already in use.")


def _validate_variants(payload: AdminProductWrite) -> None:
    sizes = [variant.size for variant in payload.variants]
    if any(not size for size in sizes):
        raise _bad_request("INVALID_VARIANT", "Each variant needs a size.")
    if len(sizes) != len(set(sizes)):
        raise _bad_request("INVALID_VARIANT", "Each size can appear only once.")


def _apply_variants(db: Session, product: Product, payload: AdminProductWrite) -> None:
    price_paise, compare_at = _selling_prices(payload.regular_price_paise, payload.sale_price_paise)
    existing_by_size: dict[str | None, ProductVariant] = {}
    for variant in product.variants:
        current = existing_by_size.get(variant.size)
        if current is None or (variant.is_active and not current.is_active):
            existing_by_size[variant.size] = variant

    keep_ids: set[UUID] = set()
    incoming_skus = [variant.sku for variant in payload.variants]
    reusable_ids = {variant.id for variant in existing_by_size.values()}
    _assert_unique_skus(db, incoming_skus, exclude_variant_ids=reusable_ids)

    for item in payload.variants:
        variant = existing_by_size.get(item.size)
        if variant is None:
            variant = ProductVariant(product_id=product.id, size=item.size)
            db.add(variant)
            product.variants.append(variant)
        variant.sku = item.sku
        variant.color = payload.color
        variant.color_hex = payload.color_hex
        variant.price_paise = price_paise
        variant.compare_at_price_paise = compare_at
        variant.stock_quantity = item.stock_quantity
        variant.is_active = True
        db.flush()
        keep_ids.add(variant.id)

    for variant in product.variants:
        if variant.id not in keep_ids:
            variant.is_active = False


def _serialize_product(product: Product) -> AdminProductDetail:
    active = _active_variants(product) or list(product.variants)
    sample = active[0] if active else None
    regular, sale = _price_pair_from_variant(sample) if sample else (0, None)
    images = sorted(product.images, key=lambda image: (image.sort_order, str(image.id)))
    return AdminProductDetail(
        id=product.id,
        name=product.name,
        slug=product.slug,
        description=product.description,
        brand=product.brand,
        status=product.status,
        category_id=product.category_id,
        category_name=product.category.name,
        is_featured=product.is_featured,
        is_new_arrival=product.is_new_arrival,
        style=product.style,
        color=sample.color if sample else None,
        color_hex=sample.color_hex if sample else None,
        regular_price_paise=regular,
        sale_price_paise=sale,
        variants=[
            AdminVariant(
                id=variant.id,
                sku=variant.sku,
                size=variant.size,
                color=variant.color,
                color_hex=variant.color_hex,
                price_paise=variant.price_paise,
                compare_at_price_paise=variant.compare_at_price_paise,
                stock_quantity=variant.stock_quantity,
                is_active=variant.is_active,
            )
            for variant in sorted(product.variants, key=lambda item: (not item.is_active, item.size or "", item.sku))
        ],
        images=[
            AdminProductImage(
                id=image.id,
                url=image.url,
                alt_text=image.alt_text,
                sort_order=image.sort_order,
                is_primary=image.is_primary,
                color=image.color,
                view_kind=image.view_kind,
            )
            for image in images
        ],
    )


def _get_product(db: Session, product_id: UUID) -> Product:
    product = db.scalar(_product_query().where(Product.id == product_id))
    if product is None:
        raise _not_found("Product not found.")
    return product


def list_admin_products(
    db: Session,
    *,
    q: str | None,
    category_id: UUID | None,
    status_filter: str | None,
    page: int,
    page_size: int,
) -> AdminProductListResponse:
    filters = []
    if status_filter:
        if status_filter not in {"draft", "active", "archived"}:
            raise _bad_request("INVALID_STATUS", "Status must be draft, active or archived.")
        filters.append(Product.status == status_filter)
    if category_id:
        filters.append(Product.category_id == category_id)
    if q:
        pattern = f"%{q.strip()}%"
        sku_match = select(ProductVariant.product_id).where(ProductVariant.sku.ilike(pattern))
        filters.append(
            or_(
                Product.name.ilike(pattern),
                Product.brand.ilike(pattern),
                Product.slug.ilike(pattern),
                Product.id.in_(sku_match),
            )
        )

    count_query = select(func.count()).select_from(Product)
    list_query = _product_query().order_by(Product.updated_at.desc(), Product.name)
    if filters:
        count_query = count_query.where(*filters)
        list_query = list_query.where(*filters)

    total = db.scalar(count_query) or 0
    products = list(db.scalars(list_query.offset((page - 1) * page_size).limit(page_size)).all())
    items: list[AdminProductListItem] = []
    for product in products:
        active = _active_variants(product)
        sample = active[0] if active else (product.variants[0] if product.variants else None)
        regular, sale = _price_pair_from_variant(sample) if sample else (0, None)
        thumbnail = next((image.url for image in product.images if image.is_primary), None)
        if thumbnail is None and product.images:
            thumbnail = product.images[0].url
        items.append(
            AdminProductListItem(
                id=product.id,
                name=product.name,
                slug=product.slug,
                brand=product.brand,
                status=product.status,
                category_id=product.category_id,
                category_name=product.category.name,
                thumbnail_url=thumbnail,
                regular_price_paise=regular,
                sale_price_paise=sale,
                total_stock=sum(variant.stock_quantity for variant in active),
                is_featured=product.is_featured,
                is_new_arrival=product.is_new_arrival,
                color=sample.color if sample else None,
            )
        )
    return AdminProductListResponse(items=items, page=page, page_size=page_size, total=total)


def get_admin_product(db: Session, product_id: UUID) -> AdminProductDetail:
    return _serialize_product(_get_product(db, product_id))


def create_product(db: Session, payload: AdminProductWrite) -> AdminProductDetail:
    category = db.get(Category, payload.category_id)
    if category is None:
        raise _bad_request("INVALID_CATEGORY", "Choose an existing category.")
    _validate_variants(payload)
    _assert_unique_product_slug(db, payload.slug)
    _selling_prices(payload.regular_price_paise, payload.sale_price_paise)

    product = Product(
        category_id=payload.category_id,
        name=payload.name,
        slug=payload.slug,
        description=payload.description,
        brand=payload.brand,
        status=payload.status,
        is_featured=payload.is_featured,
        is_new_arrival=payload.is_new_arrival,
        style=payload.style,
    )
    db.add(product)
    db.flush()
    _apply_variants(db, product, payload)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict("CONFLICT", "The product could not be saved because a unique value is already in use.") from exc
    return get_admin_product(db, product.id)


def update_product(db: Session, product_id: UUID, payload: AdminProductWrite) -> AdminProductDetail:
    product = _get_product(db, product_id)
    if product.status == "archived" and payload.status != "draft":
        raise _bad_request("PRODUCT_ARCHIVED", "Restore this product before publishing it.")
    category = db.get(Category, payload.category_id)
    if category is None:
        raise _bad_request("INVALID_CATEGORY", "Choose an existing category.")
    _validate_variants(payload)
    _assert_unique_product_slug(db, payload.slug, exclude_id=product.id)
    _selling_prices(payload.regular_price_paise, payload.sale_price_paise)

    product.category_id = payload.category_id
    product.name = payload.name
    product.slug = payload.slug
    product.description = payload.description
    product.brand = payload.brand
    product.status = payload.status if product.status != "archived" else "archived"
    product.is_featured = payload.is_featured
    product.is_new_arrival = payload.is_new_arrival
    product.style = payload.style
    _apply_variants(db, product, payload)
    for image in product.images:
        image.color = payload.color
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict("CONFLICT", "The product could not be saved because a unique value is already in use.") from exc
    return get_admin_product(db, product.id)


def archive_product(db: Session, product_id: UUID) -> AdminProductDetail:
    product = _get_product(db, product_id)
    product.status = "archived"
    db.commit()
    return get_admin_product(db, product.id)


def restore_product(db: Session, product_id: UUID) -> AdminProductDetail:
    product = _get_product(db, product_id)
    if product.status != "archived":
        raise _bad_request("NOT_ARCHIVED", "Only archived products can be restored.")
    product.status = "draft"
    db.commit()
    return get_admin_product(db, product.id)


def _normalize_primary(product: Product) -> None:
    images = sorted(product.images, key=lambda image: (image.sort_order, str(image.id)))
    if not images:
        return
    primary = next((image for image in images if image.is_primary), images[0])
    for image in images:
        image.is_primary = image.id == primary.id


async def add_product_image(
    db: Session,
    product_id: UUID,
    upload: UploadFile,
    *,
    alt_text: str,
    view_kind: str = "front",
) -> AdminProductDetail:
    product = _get_product(db, product_id)
    if len(product.images) >= MAX_PRODUCT_IMAGES:
        raise _bad_request("TOO_MANY_IMAGES", f"A product can have at most {MAX_PRODUCT_IMAGES} images.")
    cleaned_alt = alt_text.strip()
    if len(cleaned_alt) < 3 or len(cleaned_alt) > 160:
        raise _bad_request("INVALID_IMAGE", "Alternative text must be between 3 and 160 characters.")
    if view_kind not in {"front", "detail", "angle", "worn"}:
        raise _bad_request("INVALID_IMAGE", "Choose a valid image view.")

    data, content_type = await read_validated_image(upload)
    storage = get_storage()
    filename = new_media_filename(content_type)
    public_url = storage.save(filename, data)
    color = next((variant.color for variant in product.variants if variant.is_active), None)
    image = ProductImage(
        product_id=product.id,
        url=public_url,
        alt_text=cleaned_alt,
        sort_order=len(product.images),
        is_primary=not product.images,
        color=color,
        view_kind=view_kind,
    )
    db.add(image)
    try:
        db.commit()
    except Exception:
        db.rollback()
        storage.delete(public_url)
        raise
    return get_admin_product(db, product.id)


def update_product_image(db: Session, product_id: UUID, image_id: UUID, payload: ImageUpdate) -> AdminProductDetail:
    product = _get_product(db, product_id)
    image = next((item for item in product.images if item.id == image_id), None)
    if image is None:
        raise _not_found("Image not found.")
    data = payload.model_dump(exclude_unset=True)
    if "alt_text" in data and data["alt_text"]:
        image.alt_text = data["alt_text"]
    if "view_kind" in data and data["view_kind"]:
        image.view_kind = data["view_kind"]
    if "sort_order" in data and data["sort_order"] is not None:
        image.sort_order = data["sort_order"]
    if data.get("is_primary") is True:
        for item in product.images:
            item.is_primary = False
        db.flush()
        image.is_primary = True
    elif data.get("is_primary") is False and image.is_primary:
        raise _bad_request("PRIMARY_REQUIRED", "Choose another primary image before clearing this one.")
    db.commit()
    return get_admin_product(db, product.id)


async def replace_product_image(
    db: Session,
    product_id: UUID,
    image_id: UUID,
    upload: UploadFile,
) -> AdminProductDetail:
    product = _get_product(db, product_id)
    image = next((item for item in product.images if item.id == image_id), None)
    if image is None:
        raise _not_found("Image not found.")
    data, content_type = await read_validated_image(upload)
    storage = get_storage()
    filename = new_media_filename(content_type)
    public_url = storage.save(filename, data)
    previous_url = image.url
    image.url = public_url
    try:
        db.commit()
    except Exception:
        db.rollback()
        storage.delete(public_url)
        raise
    storage.delete(previous_url)
    return get_admin_product(db, product.id)


def reorder_product_images(db: Session, product_id: UUID, payload: ImageOrderUpdate) -> AdminProductDetail:
    product = _get_product(db, product_id)
    current_ids = {image.id for image in product.images}
    if set(payload.image_ids) != current_ids or len(payload.image_ids) != len(current_ids):
        raise _bad_request("INVALID_IMAGE_ORDER", "Send every product image exactly once.")
    images_by_id = {image.id: image for image in product.images}
    for index, image_id in enumerate(payload.image_ids):
        images_by_id[image_id].sort_order = index
    db.commit()
    return get_admin_product(db, product.id)


def delete_product_image(db: Session, product_id: UUID, image_id: UUID) -> AdminProductDetail:
    product = _get_product(db, product_id)
    image = next((item for item in product.images if item.id == image_id), None)
    if image is None:
        raise _not_found("Image not found.")
    previous_url = image.url
    db.delete(image)
    db.flush()
    db.expire(product, ["images"])
    product = _get_product(db, product_id)
    _normalize_primary(product)
    db.commit()
    get_storage().delete(previous_url)
    return get_admin_product(db, product.id)


def list_inventory(
    db: Session,
    *,
    q: str | None,
    low_stock: bool | None,
    page: int,
    page_size: int,
) -> InventoryListResponse:
    threshold = get_settings().low_stock_threshold
    filters = []
    if q:
        pattern = f"%{q.strip()}%"
        filters.append(or_(Product.name.ilike(pattern), ProductVariant.sku.ilike(pattern), Product.slug.ilike(pattern)))
    if low_stock:
        filters.extend([ProductVariant.is_active.is_(True), ProductVariant.stock_quantity <= threshold])

    query = (
        select(ProductVariant, Product)
        .join(Product, Product.id == ProductVariant.product_id)
        .order_by(ProductVariant.stock_quantity.asc(), Product.name, ProductVariant.sku)
    )
    count_query = select(func.count()).select_from(ProductVariant).join(Product, Product.id == ProductVariant.product_id)
    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)

    total = db.scalar(count_query) or 0
    rows = db.execute(query.offset((page - 1) * page_size).limit(page_size)).all()
    return InventoryListResponse(
        items=[
            InventoryItem(
                variant_id=variant.id,
                product_id=product.id,
                product_name=product.name,
                product_slug=product.slug,
                product_status=product.status,
                sku=variant.sku,
                size=variant.size,
                color=variant.color,
                stock_quantity=variant.stock_quantity,
                is_active=variant.is_active,
                low_stock=variant.is_active and variant.stock_quantity <= threshold,
            )
            for variant, product in rows
        ],
        page=page,
        page_size=page_size,
        total=total,
        low_stock_threshold=threshold,
    )

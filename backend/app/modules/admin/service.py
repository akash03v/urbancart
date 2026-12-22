from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import Select, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.common.errors import error_body
from app.modules.admin.schemas import (
    AdminCategory,
    AdminCategoryListResponse,
    AdminCustomerDetail,
    AdminCustomerListItem,
    AdminCustomerListResponse,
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
    InventoryMovementItem,
    InventoryMovementListResponse,
    InventorySummary,
    LowStockAlert,
    StockAdjustment,
)
from app.modules.catalog.models import Category, Product, ProductImage, ProductVariant
from app.modules.inventory.models import InventoryMovement
from app.modules.orders.service import dashboard_order_stats
from app.modules.inventory.service import (
    get_low_stock_threshold,
    record_stock_movement,
    set_variant_stock,
    update_low_stock_threshold,
)
from app.modules.media.storage import get_storage
from app.modules.media.validation import new_media_filename, read_validated_image
from app.modules.users.models import User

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


def _thumbnail_url(product: Product) -> str | None:
    thumbnail = next((image.url for image in product.images if image.is_primary), None)
    if thumbnail is None and product.images:
        thumbnail = product.images[0].url
    return thumbnail


def _stock_status(quantity: int, threshold: int) -> str:
    if quantity <= 0:
        return "out_of_stock"
    if quantity <= threshold:
        return "low_stock"
    return "in_stock"


def _stock_units(db: Session, product_status: str) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(ProductVariant.stock_quantity), 0))
        .join(Product, Product.id == ProductVariant.product_id)
        .where(Product.status == product_status, ProductVariant.is_active.is_(True))
    )
    return int(total or 0)


def _serialize_movement(movement: InventoryMovement, product: Product, variant: ProductVariant, admin: User | None) -> InventoryMovementItem:
    return InventoryMovementItem(
        id=movement.id,
        variant_id=movement.variant_id,
        product_id=movement.product_id,
        product_name=product.name,
        sku=variant.sku,
        size=variant.size,
        reason=movement.reason,
        quantity_before=movement.quantity_before,
        quantity_after=movement.quantity_after,
        quantity_delta=movement.quantity_delta,
        note=movement.note,
        admin_name=admin.full_name if admin else None,
        created_at=movement.created_at,
    )


def get_dashboard_summary(db: Session) -> DashboardSummary:
    threshold = get_low_stock_threshold(db)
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

    customer_filter = User.role == "customer"
    registered_customers = db.scalar(select(func.count()).select_from(User).where(customer_filter)) or 0
    verified_customers = (
        db.scalar(select(func.count()).select_from(User).where(customer_filter, User.email_verified.is_(True))) or 0
    )

    alert_rows = db.execute(
        select(ProductVariant, Product)
        .join(Product, Product.id == ProductVariant.product_id)
        .where(
            Product.status == "active",
            ProductVariant.is_active.is_(True),
            ProductVariant.stock_quantity <= threshold,
        )
        .order_by(ProductVariant.stock_quantity.asc(), Product.name, ProductVariant.sku)
        .limit(8)
    ).all()

    recent_rows = db.execute(
        select(InventoryMovement, Product, ProductVariant, User)
        .join(Product, Product.id == InventoryMovement.product_id)
        .join(ProductVariant, ProductVariant.id == InventoryMovement.variant_id)
        .outerjoin(User, User.id == InventoryMovement.admin_user_id)
        .order_by(InventoryMovement.created_at.desc())
        .limit(8)
    ).all()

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
        registered_customers=registered_customers,
        verified_customers=verified_customers,
        unverified_customers=max(registered_customers - verified_customers, 0),
        published_stock_units=_stock_units(db, "active"),
        draft_stock_units=_stock_units(db, "draft"),
        archived_stock_units=_stock_units(db, "archived"),
        low_stock_alerts=[
            LowStockAlert(
                variant_id=variant.id,
                product_id=product.id,
                product_name=product.name,
                sku=variant.sku,
                size=variant.size,
                stock_quantity=variant.stock_quantity,
                product_status=product.status,
            )
            for variant, product in alert_rows
        ],
        recent_movements=[
            _serialize_movement(movement, product, variant, admin)
            for movement, product, variant, admin in recent_rows
        ],
        **dashboard_order_stats(db),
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


def _apply_variants(
    db: Session,
    product: Product,
    payload: AdminProductWrite,
    admin_user_id: UUID | None,
) -> None:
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

    if reusable_ids:
        locked = {
            variant.id: variant
            for variant in db.scalars(
                select(ProductVariant).where(ProductVariant.id.in_(reusable_ids)).with_for_update()
            ).all()
        }
        for size, variant in list(existing_by_size.items()):
            existing_by_size[size] = locked.get(variant.id, variant)

    for item in payload.variants:
        variant = existing_by_size.get(item.size)
        is_new = variant is None
        if is_new:
            variant = ProductVariant(product_id=product.id, size=item.size, stock_quantity=0)
            db.add(variant)
            product.variants.append(variant)
        previous = 0 if is_new else variant.stock_quantity
        if item.stock_quantity < (variant.reserved_quantity or 0):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_body(
                    "STOCK_RESERVED",
                    "Stock cannot be reduced below the quantity reserved for unpaid or open orders.",
                ),
            )
        variant.sku = item.sku
        variant.color = payload.color
        variant.color_hex = payload.color_hex
        variant.price_paise = price_paise
        variant.compare_at_price_paise = compare_at
        variant.stock_quantity = item.stock_quantity
        variant.is_active = True
        db.flush()
        record_stock_movement(
            db,
            variant,
            quantity_before=previous,
            quantity_after=item.stock_quantity,
            reason="correction",
            admin_user_id=admin_user_id,
            note="Product editor stock update",
        )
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


def create_product(db: Session, payload: AdminProductWrite, admin_user_id: UUID | None = None) -> AdminProductDetail:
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
    _apply_variants(db, product, payload, admin_user_id)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _conflict("CONFLICT", "The product could not be saved because a unique value is already in use.") from exc
    return get_admin_product(db, product.id)


def update_product(
    db: Session,
    product_id: UUID,
    payload: AdminProductWrite,
    admin_user_id: UUID | None = None,
) -> AdminProductDetail:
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
    _apply_variants(db, product, payload, admin_user_id)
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
    status_filter: str | None = None,
    stock_status: str | None = None,
) -> InventoryListResponse:
    threshold = get_low_stock_threshold(db)
    filters = []
    if q:
        pattern = f"%{q.strip()}%"
        filters.append(or_(Product.name.ilike(pattern), ProductVariant.sku.ilike(pattern), Product.slug.ilike(pattern)))
    if status_filter:
        if status_filter not in {"draft", "active", "archived"}:
            raise _bad_request("INVALID_STATUS", "Status must be draft, active or archived.")
        filters.append(Product.status == status_filter)
    if low_stock:
        filters.extend([ProductVariant.is_active.is_(True), ProductVariant.stock_quantity <= threshold])
    if stock_status:
        if stock_status not in {"in_stock", "low_stock", "out_of_stock"}:
            raise _bad_request("INVALID_STOCK_STATUS", "Stock status must be in_stock, low_stock or out_of_stock.")
        if stock_status == "in_stock":
            filters.append(ProductVariant.stock_quantity > 0)
        elif stock_status == "low_stock":
            filters.extend(
                [
                    ProductVariant.is_active.is_(True),
                    ProductVariant.stock_quantity > 0,
                    ProductVariant.stock_quantity <= threshold,
                ]
            )
        else:
            filters.append(ProductVariant.stock_quantity == 0)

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
    product_ids = {product.id for _, product in rows}
    thumbnails: dict[UUID, str] = {}
    if product_ids:
        images = list(db.scalars(select(ProductImage).where(ProductImage.product_id.in_(product_ids))).all())
        for image in sorted(images, key=lambda item: (not item.is_primary, item.sort_order, str(item.id))):
            thumbnails.setdefault(image.product_id, image.url)

    return InventoryListResponse(
        items=[
            InventoryItem(
                variant_id=variant.id,
                product_id=product.id,
                product_name=product.name,
                product_slug=product.slug,
                product_status=product.status,
                thumbnail_url=thumbnails.get(product.id),
                sku=variant.sku,
                size=variant.size,
                color=variant.color,
                stock_quantity=variant.stock_quantity,
                is_active=variant.is_active,
                low_stock=variant.is_active and variant.stock_quantity <= threshold,
                stock_status=_stock_status(variant.stock_quantity, threshold),
            )
            for variant, product in rows
        ],
        page=page,
        page_size=page_size,
        total=total,
        low_stock_threshold=threshold,
    )


def get_inventory_summary(db: Session) -> InventorySummary:
    threshold = get_low_stock_threshold(db)
    total_variants = db.scalar(select(func.count()).select_from(ProductVariant)) or 0
    in_stock_variants = (
        db.scalar(
            select(func.count()).select_from(ProductVariant).where(
                ProductVariant.is_active.is_(True),
                ProductVariant.stock_quantity > 0,
            )
        )
        or 0
    )
    low_stock_variants = (
        db.scalar(
            select(func.count()).select_from(ProductVariant).where(
                ProductVariant.is_active.is_(True),
                ProductVariant.stock_quantity > 0,
                ProductVariant.stock_quantity <= threshold,
            )
        )
        or 0
    )
    out_of_stock_variants = (
        db.scalar(
            select(func.count()).select_from(ProductVariant).where(
                ProductVariant.is_active.is_(True),
                ProductVariant.stock_quantity == 0,
            )
        )
        or 0
    )
    return InventorySummary(
        total_variants=total_variants,
        in_stock_variants=in_stock_variants,
        low_stock_variants=low_stock_variants,
        out_of_stock_variants=out_of_stock_variants,
        published_stock_units=_stock_units(db, "active"),
        draft_stock_units=_stock_units(db, "draft"),
        archived_stock_units=_stock_units(db, "archived"),
        low_stock_threshold=threshold,
    )


def adjust_inventory(
    db: Session,
    variant_id: UUID,
    payload: StockAdjustment,
    admin_user_id: UUID,
) -> InventoryItem:
    variant = set_variant_stock(
        db,
        variant_id,
        stock_quantity=payload.stock_quantity,
        reason=payload.reason,
        admin_user_id=admin_user_id,
        note=payload.note,
        commit=True,
    )
    product = db.get(Product, variant.product_id)
    if product is None:
        raise _not_found("Product not found.")
    threshold = get_low_stock_threshold(db)
    images = list(db.scalars(select(ProductImage).where(ProductImage.product_id == product.id)).all())
    thumbnail = None
    for image in sorted(images, key=lambda item: (not item.is_primary, item.sort_order, str(item.id))):
        thumbnail = image.url
        break
    return InventoryItem(
        variant_id=variant.id,
        product_id=product.id,
        product_name=product.name,
        product_slug=product.slug,
        product_status=product.status,
        thumbnail_url=thumbnail,
        sku=variant.sku,
        size=variant.size,
        color=variant.color,
        stock_quantity=variant.stock_quantity,
        is_active=variant.is_active,
        low_stock=variant.is_active and variant.stock_quantity <= threshold,
        stock_status=_stock_status(variant.stock_quantity, threshold),
    )


def list_inventory_movements(
    db: Session,
    *,
    variant_id: UUID | None,
    page: int,
    page_size: int,
) -> InventoryMovementListResponse:
    filters = []
    if variant_id is not None:
        filters.append(InventoryMovement.variant_id == variant_id)
    query = (
        select(InventoryMovement, Product, ProductVariant, User)
        .join(Product, Product.id == InventoryMovement.product_id)
        .join(ProductVariant, ProductVariant.id == InventoryMovement.variant_id)
        .outerjoin(User, User.id == InventoryMovement.admin_user_id)
        .order_by(InventoryMovement.created_at.desc())
    )
    count_query = select(func.count()).select_from(InventoryMovement)
    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)
    total = db.scalar(count_query) or 0
    rows = db.execute(query.offset((page - 1) * page_size).limit(page_size)).all()
    return InventoryMovementListResponse(
        items=[_serialize_movement(movement, product, variant, admin) for movement, product, variant, admin in rows],
        page=page,
        page_size=page_size,
        total=total,
    )


def save_low_stock_threshold(db: Session, threshold: int) -> int:
    return update_low_stock_threshold(db, threshold)


def _customer_providers(user: User) -> list[str]:
    providers: list[str] = []
    if user.password_hash:
        providers.append("password")
    for account in user.oauth_accounts:
        if account.provider not in providers:
            providers.append(account.provider)
    return providers


def _serialize_customer(user: User) -> AdminCustomerListItem:
    return AdminCustomerListItem(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        email_verified=user.email_verified,
        is_active=user.is_active,
        created_at=user.created_at,
        has_password=user.password_hash is not None,
        auth_providers=_customer_providers(user),
    )


def list_customers(
    db: Session,
    *,
    q: str | None,
    email_verified: bool | None,
    is_active: bool | None,
    sort: str | None,
    page: int,
    page_size: int,
) -> AdminCustomerListResponse:
    filters = [User.role == "customer"]
    if q:
        pattern = f"%{q.strip()}%"
        filters.append(or_(User.full_name.ilike(pattern), User.email.ilike(pattern)))
    if email_verified is not None:
        filters.append(User.email_verified.is_(email_verified))
    if is_active is not None:
        filters.append(User.is_active.is_(is_active))

    sort_key = sort or "newest"
    order_by = {
        "newest": (User.created_at.desc(), User.email.asc()),
        "oldest": (User.created_at.asc(), User.email.asc()),
        "name_asc": (User.full_name.asc(), User.email.asc()),
        "name_desc": (User.full_name.desc(), User.email.asc()),
        "email_asc": (User.email.asc(),),
        "email_desc": (User.email.desc(),),
    }.get(sort_key)
    if order_by is None:
        raise _bad_request("INVALID_SORT", "Sort must be newest, oldest, name_asc, name_desc, email_asc or email_desc.")

    count_query = select(func.count()).select_from(User).where(*filters)
    total = db.scalar(count_query) or 0
    users = list(
        db.scalars(
            select(User)
            .options(selectinload(User.oauth_accounts))
            .where(*filters)
            .order_by(*order_by)
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    registered_customers = db.scalar(select(func.count()).select_from(User).where(User.role == "customer")) or 0
    verified_customers = (
        db.scalar(
            select(func.count()).select_from(User).where(User.role == "customer", User.email_verified.is_(True))
        )
        or 0
    )
    return AdminCustomerListResponse(
        items=[_serialize_customer(user) for user in users],
        page=page,
        page_size=page_size,
        total=total,
        registered_customers=registered_customers,
        verified_customers=verified_customers,
    )


def get_customer(db: Session, customer_id: UUID) -> AdminCustomerDetail:
    user = db.scalar(
        select(User).options(selectinload(User.oauth_accounts)).where(User.id == customer_id, User.role == "customer")
    )
    if user is None:
        raise _not_found("Customer not found.")
    item = _serialize_customer(user)
    return AdminCustomerDetail(**item.model_dump(), phone=user.phone, updated_at=user.updated_at)


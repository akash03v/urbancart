from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.common.errors import error_body
from app.modules.cart.identity import ShopOwner, ensure_guest_wishlist, ensure_user_wishlist
from app.modules.cart.service import add_cart_item, merge_guest_cart
from app.modules.catalog.models import Product
from app.modules.catalog.service import _price_pair, _primary_image_url
from app.modules.inventory.availability import available_quantity
from app.modules.wishlist.identity_ops import get_guest_wishlist, get_user_wishlist, merge_guest_wishlist
from app.modules.wishlist.models import Wishlist, WishlistItem
from app.modules.wishlist.schemas import WishlistProduct, WishlistResponse, WishlistVariantOption


def _http_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def resolve_wishlist(db: Session, owner: ShopOwner, *, create: bool) -> Wishlist | None:
    if owner.user is not None:
        if owner.guest_token_hash:
            merge_guest_cart(db, owner.user, owner.guest_token_hash)
            db.commit()
        if create:
            return ensure_user_wishlist(db, owner.user)
        return get_user_wishlist(db, owner.user.id)

    if not owner.guest_token_hash:
        return None
    if create:
        return ensure_guest_wishlist(db, owner.guest_token_hash)
    return get_guest_wishlist(db, owner.guest_token_hash)


def _serialize_wishlist(db: Session, wishlist: Wishlist | None) -> WishlistResponse:
    if wishlist is None:
        return WishlistResponse(items=[], item_count=0, product_ids=[])

    items = db.scalars(
        select(WishlistItem)
        .options(selectinload(WishlistItem.product).selectinload(Product.images), selectinload(WishlistItem.product).selectinload(Product.variants))
        .where(WishlistItem.wishlist_id == wishlist.id)
        .order_by(WishlistItem.created_at.desc())
    ).all()

    products: list[WishlistProduct] = []
    product_ids = []
    for item in items:
        product = item.product
        if product is None or product.status != "active":
            continue
        active_variants = [variant for variant in product.variants if variant.is_active]
        if not active_variants:
            continue
        min_price = min(variant.price_paise for variant in active_variants)
        regular, discounted = _price_pair(
            min_price,
            min((variant.compare_at_price_paise for variant in active_variants if variant.compare_at_price_paise), default=None),
        )
        products.append(
            WishlistProduct(
                product_id=product.id,
                name=product.name,
                slug=product.slug,
                brand=product.brand,
                image_url=_primary_image_url(product),
                min_price_paise=min_price,
                regular_price_paise=regular,
                discounted_price_paise=discounted,
                in_stock=any(available_quantity(variant) > 0 for variant in active_variants),
                variants=[
                    WishlistVariantOption(
                        id=variant.id,
                        size=variant.size,
                        sku=variant.sku,
                        stock_quantity=available_quantity(variant),
                        in_stock=available_quantity(variant) > 0,
                        price_paise=variant.price_paise,
                    )
                    for variant in sorted(active_variants, key=lambda row: row.size or "")
                ],
            )
        )
        product_ids.append(product.id)
    return WishlistResponse(items=products, item_count=len(products), product_ids=product_ids)


def get_wishlist(db: Session, owner: ShopOwner) -> WishlistResponse:
    wishlist = resolve_wishlist(db, owner, create=False)
    return _serialize_wishlist(db, wishlist)


def add_wishlist_item(db: Session, owner: ShopOwner, product_id: UUID) -> WishlistResponse:
    product = db.scalar(
        select(Product).options(selectinload(Product.variants), selectinload(Product.images)).where(Product.id == product_id)
    )
    if product is None or product.status != "active" or not any(variant.is_active for variant in product.variants):
        raise _http_error(status.HTTP_404_NOT_FOUND, "PRODUCT_NOT_FOUND", "Product not found.")

    wishlist = resolve_wishlist(db, owner, create=True)
    assert wishlist is not None
    existing = db.scalar(
        select(WishlistItem).where(WishlistItem.wishlist_id == wishlist.id, WishlistItem.product_id == product_id)
    )
    if existing is None:
        db.add(WishlistItem(wishlist_id=wishlist.id, product_id=product_id))
        db.commit()
    return _serialize_wishlist(db, wishlist)


def remove_wishlist_item(db: Session, owner: ShopOwner, product_id: UUID) -> WishlistResponse:
    wishlist = resolve_wishlist(db, owner, create=False)
    if wishlist is None:
        return _serialize_wishlist(db, None)
    item = db.scalar(
        select(WishlistItem).where(WishlistItem.wishlist_id == wishlist.id, WishlistItem.product_id == product_id)
    )
    if item is not None:
        db.delete(item)
        db.commit()
    return _serialize_wishlist(db, wishlist)


def move_wishlist_item_to_cart(db: Session, owner: ShopOwner, product_id: UUID, variant_id: UUID, quantity: int):
    wishlist = resolve_wishlist(db, owner, create=False)
    if wishlist is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "That product is not in your wishlist.")
    item = db.scalar(
        select(WishlistItem).where(WishlistItem.wishlist_id == wishlist.id, WishlistItem.product_id == product_id)
    )
    if item is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "That product is not in your wishlist.")

    product = db.get(Product, product_id)
    variant_ids = {variant.id for variant in (product.variants if product else [])}
    if variant_id not in variant_ids:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "VARIANT_UNAVAILABLE", "Choose a size that belongs to this product.")

    cart = add_cart_item(db, owner, variant_id, quantity)
    db.delete(item)
    db.commit()
    return cart, _serialize_wishlist(db, wishlist)

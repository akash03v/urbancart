from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.common.errors import error_body
from app.modules.cart.identity import (
    ShopOwner,
    ensure_guest_cart,
    ensure_user_cart,
    get_guest_cart,
    get_user_cart,
)
from app.modules.cart.models import Cart, CartItem
from app.modules.cart.schemas import AppliedCoupon, CartLine, CartResponse
from app.modules.catalog.models import Product, ProductVariant
from app.modules.catalog.service import _primary_image_url
from app.modules.coupons.service import calculate_discount_paise, evaluate_coupon, get_coupon_by_code
from app.modules.inventory.availability import available_quantity
from app.modules.wishlist.identity_ops import merge_guest_wishlist


def _http_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def _variant_label(variant: ProductVariant) -> str:
    parts = [part for part in (variant.color, variant.size) if part]
    return " / ".join(parts) if parts else variant.sku


def _load_variant(db: Session, variant_id: UUID) -> ProductVariant:
    variant = db.scalar(
        select(ProductVariant)
        .options(selectinload(ProductVariant.product).selectinload(Product.images))
        .where(ProductVariant.id == variant_id)
    )
    if variant is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "VARIANT_NOT_FOUND", "That size is not available.")
    return variant


def _assert_purchasable(variant: ProductVariant, quantity: int) -> None:
    product = variant.product
    if product.status != "active" or not variant.is_active:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "VARIANT_UNAVAILABLE", "That size is no longer available.")
    available = available_quantity(variant)
    if available < quantity:
        raise _http_error(
            status.HTTP_400_BAD_REQUEST,
            "INSUFFICIENT_STOCK",
            f"Only {available} left for SKU {variant.sku}.",
        )


def _serialize_cart(db: Session, cart: Cart | None) -> CartResponse:
    if cart is None:
        return CartResponse(items=[], item_count=0, subtotal_paise=0, discount_paise=0, total_paise=0)

    items = db.scalars(
        select(CartItem)
        .options(selectinload(CartItem.variant).selectinload(ProductVariant.product).selectinload(Product.images))
        .where(CartItem.cart_id == cart.id)
        .order_by(CartItem.created_at.asc())
    ).all()

    lines: list[CartLine] = []
    subtotal = 0
    item_count = 0
    for item in items:
        variant = item.variant
        product = variant.product
        available_units = available_quantity(variant)
        available = product.status == "active" and variant.is_active and available_units >= item.quantity
        unit_price = variant.price_paise
        line_total = unit_price * item.quantity
        if available:
            subtotal += line_total
            item_count += item.quantity
        lines.append(
            CartLine(
                id=item.id,
                variant_id=variant.id,
                product_id=product.id,
                product_name=product.name,
                product_slug=product.slug,
                variant_label=_variant_label(variant),
                sku=variant.sku,
                size=variant.size,
                unit_price_paise=unit_price,
                quantity=item.quantity,
                line_total_paise=line_total,
                stock_quantity=available_units,
                image_url=_primary_image_url(product),
                available=available,
            )
        )

    coupon = None
    coupon_error = None
    discount = 0
    if cart.coupon_code:
        try:
            applied = evaluate_coupon(db, cart.coupon_code, subtotal, user_id=cart.user_id)
            discount = calculate_discount_paise(applied, subtotal)
            coupon = AppliedCoupon(code=applied.code, discount_paise=discount, description=applied.description)
        except HTTPException as exc:
            coupon_error = str(exc.detail.get("error", {}).get("message") if isinstance(exc.detail, dict) else "This coupon cannot be applied.")
            stored = get_coupon_by_code(db, cart.coupon_code)
            coupon = AppliedCoupon(code=cart.coupon_code, discount_paise=0, description=stored.description if stored else None)

    return CartResponse(
        items=lines,
        item_count=item_count,
        subtotal_paise=subtotal,
        discount_paise=discount,
        total_paise=subtotal - discount,
        coupon=coupon,
        coupon_error=coupon_error,
        checkout_available=bool(lines) and all(line.available for line in lines),
    )


def merge_guest_shop(db: Session, user, raw_guest_token: str | None) -> None:
    if not raw_guest_token:
        return
    from app.core.security import hash_token

    merge_guest_cart(db, user, hash_token(raw_guest_token))
    db.commit()


def merge_guest_cart(db: Session, user, guest_token_hash: str | None) -> None:
    if not guest_token_hash:
        return
    guest_cart = get_guest_cart(db, guest_token_hash)
    user_cart = ensure_user_cart(db, user)
    if guest_cart is None:
        merge_guest_wishlist(db, user, guest_token_hash)
        return

    guest_items = db.scalars(select(CartItem).where(CartItem.cart_id == guest_cart.id)).all()
    user_items = {item.variant_id: item for item in db.scalars(select(CartItem).where(CartItem.cart_id == user_cart.id)).all()}

    for guest_item in guest_items:
        variant = db.get(ProductVariant, guest_item.variant_id)
        if variant is None:
            continue
        product = db.get(Product, variant.product_id)
        if product is None or product.status != "active" or not variant.is_active or available_quantity(variant) < 1:
            continue
        existing = user_items.get(guest_item.variant_id)
        combined = guest_item.quantity + (existing.quantity if existing else 0)
        quantity = min(combined, available_quantity(variant))
        if quantity < 1:
            continue
        if existing:
            existing.quantity = quantity
        else:
            created = CartItem(cart_id=user_cart.id, variant_id=guest_item.variant_id, quantity=quantity)
            db.add(created)
            user_items[guest_item.variant_id] = created

    if not user_cart.coupon_code and guest_cart.coupon_code:
        user_cart.coupon_code = guest_cart.coupon_code

    db.delete(guest_cart)
    merge_guest_wishlist(db, user, guest_token_hash)
    db.flush()


def resolve_cart(db: Session, owner: ShopOwner, *, create: bool) -> Cart | None:
    if owner.user is not None:
        if owner.guest_token_hash:
            merge_guest_cart(db, owner.user, owner.guest_token_hash)
            db.commit()
        if create:
            return ensure_user_cart(db, owner.user)
        return get_user_cart(db, owner.user.id)

    if not owner.guest_token_hash:
        return None
    if create:
        return ensure_guest_cart(db, owner.guest_token_hash)
    return get_guest_cart(db, owner.guest_token_hash)


def get_cart(db: Session, owner: ShopOwner) -> CartResponse:
    cart = resolve_cart(db, owner, create=False)
    if cart is not None:
        db.commit()
    return _serialize_cart(db, cart)


def add_cart_item(db: Session, owner: ShopOwner, variant_id: UUID, quantity: int) -> CartResponse:
    variant = _load_variant(db, variant_id)
    cart = resolve_cart(db, owner, create=True)
    assert cart is not None
    existing = db.scalar(select(CartItem).where(CartItem.cart_id == cart.id, CartItem.variant_id == variant_id))
    next_quantity = quantity + (existing.quantity if existing else 0)
    _assert_purchasable(variant, next_quantity)
    if existing:
        existing.quantity = next_quantity
    else:
        db.add(CartItem(cart_id=cart.id, variant_id=variant_id, quantity=quantity))
    db.commit()
    db.refresh(cart)
    return _serialize_cart(db, cart)


def _owned_item(db: Session, owner: ShopOwner, item_id: UUID) -> tuple[Cart, CartItem]:
    cart = resolve_cart(db, owner, create=False)
    if cart is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Bag item not found.")
    item = db.get(CartItem, item_id)
    if item is None or item.cart_id != cart.id:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Bag item not found.")
    return cart, item


def update_cart_item(db: Session, owner: ShopOwner, item_id: UUID, quantity: int) -> CartResponse:
    cart, item = _owned_item(db, owner, item_id)
    variant = _load_variant(db, item.variant_id)
    _assert_purchasable(variant, quantity)
    item.quantity = quantity
    db.commit()
    return _serialize_cart(db, cart)


def remove_cart_item(db: Session, owner: ShopOwner, item_id: UUID) -> CartResponse:
    cart, item = _owned_item(db, owner, item_id)
    db.delete(item)
    db.commit()
    return _serialize_cart(db, cart)


def clear_cart(db: Session, owner: ShopOwner) -> CartResponse:
    cart = resolve_cart(db, owner, create=False)
    if cart is None:
        return _serialize_cart(db, None)
    for item in list(cart.items):
        db.delete(item)
    cart.coupon_code = None
    db.commit()
    return _serialize_cart(db, cart)


def apply_cart_coupon(db: Session, owner: ShopOwner, code: str) -> CartResponse:
    cart = resolve_cart(db, owner, create=False)
    serialized = _serialize_cart(db, cart)
    evaluate_coupon(db, code, serialized.subtotal_paise, user_id=cart.user_id if cart is not None else None)
    if cart is None:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "CART_EMPTY", "Add items to your bag before applying a coupon.")
    cart.coupon_code = code.strip().upper()
    db.commit()
    return _serialize_cart(db, cart)


def remove_cart_coupon(db: Session, owner: ShopOwner) -> CartResponse:
    cart = resolve_cart(db, owner, create=False)
    if cart is not None:
        cart.coupon_code = None
        db.commit()
    return _serialize_cart(db, cart)

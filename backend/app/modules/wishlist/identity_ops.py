from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.catalog.models import Product
from app.modules.users.models import User
from app.modules.wishlist.models import Wishlist, WishlistItem


def get_guest_wishlist(db: Session, token_hash: str) -> Wishlist | None:
    return db.scalar(select(Wishlist).where(Wishlist.guest_token_hash == token_hash))


def get_user_wishlist(db: Session, user_id) -> Wishlist | None:
    return db.scalar(select(Wishlist).where(Wishlist.user_id == user_id))


def ensure_user_wishlist(db: Session, user: User) -> Wishlist:
    wishlist = get_user_wishlist(db, user.id)
    if wishlist is None:
        wishlist = Wishlist(user_id=user.id)
        db.add(wishlist)
        db.flush()
    return wishlist


def merge_guest_wishlist(db: Session, user: User, guest_token_hash: str | None) -> None:
    if not guest_token_hash:
        return
    guest = get_guest_wishlist(db, guest_token_hash)
    user_wishlist = ensure_user_wishlist(db, user)
    if guest is None:
        return

    existing_ids = {
        item.product_id
        for item in db.scalars(select(WishlistItem).where(WishlistItem.wishlist_id == user_wishlist.id)).all()
    }
    guest_items = db.scalars(select(WishlistItem).where(WishlistItem.wishlist_id == guest.id)).all()
    for item in guest_items:
        if item.product_id in existing_ids:
            continue
        product = db.get(Product, item.product_id)
        if product is None or product.status != "active":
            continue
        db.add(WishlistItem(wishlist_id=user_wishlist.id, product_id=item.product_id))
        existing_ids.add(item.product_id)
    db.delete(guest)
    db.flush()

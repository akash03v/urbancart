import secrets
from dataclasses import dataclass

from fastapi import Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.cookies import GUEST_COOKIE, clear_guest_cookie, set_guest_cookie
from app.core.security import hash_token
from app.modules.cart.models import Cart
from app.modules.users.models import User
from app.modules.wishlist.models import Wishlist


@dataclass
class ShopOwner:
    user: User | None
    guest_token: str | None
    guest_token_hash: str | None
    created_guest_token: str | None = None


def generate_guest_token() -> str:
    return secrets.token_urlsafe(32)


def read_guest_token(request: Request) -> str | None:
    token = request.cookies.get(GUEST_COOKIE)
    if not token:
        return None
    return token


def owner_from_request(request: Request, user: User | None, *, create_guest: bool) -> ShopOwner:
    if user is not None:
        token = read_guest_token(request)
        return ShopOwner(
            user=user,
            guest_token=token,
            guest_token_hash=hash_token(token) if token else None,
        )

    token = read_guest_token(request)
    created = None
    if not token and create_guest:
        token = generate_guest_token()
        created = token
    return ShopOwner(
        user=None,
        guest_token=token,
        guest_token_hash=hash_token(token) if token else None,
        created_guest_token=created,
    )


def apply_guest_cookie(response: Response, owner: ShopOwner) -> None:
    if owner.created_guest_token:
        set_guest_cookie(response, owner.created_guest_token)


def get_user_cart(db: Session, user_id) -> Cart | None:
    return db.scalar(select(Cart).where(Cart.user_id == user_id))


def get_guest_cart(db: Session, token_hash: str) -> Cart | None:
    return db.scalar(select(Cart).where(Cart.guest_token_hash == token_hash))


def get_user_wishlist(db: Session, user_id) -> Wishlist | None:
    return db.scalar(select(Wishlist).where(Wishlist.user_id == user_id))


def get_guest_wishlist(db: Session, token_hash: str) -> Wishlist | None:
    return db.scalar(select(Wishlist).where(Wishlist.guest_token_hash == token_hash))


def ensure_user_cart(db: Session, user: User) -> Cart:
    cart = get_user_cart(db, user.id)
    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.flush()
    return cart


def ensure_guest_cart(db: Session, token_hash: str) -> Cart:
    cart = get_guest_cart(db, token_hash)
    if cart is None:
        cart = Cart(guest_token_hash=token_hash)
        db.add(cart)
        db.flush()
    return cart


def ensure_user_wishlist(db: Session, user: User) -> Wishlist:
    wishlist = get_user_wishlist(db, user.id)
    if wishlist is None:
        wishlist = Wishlist(user_id=user.id)
        db.add(wishlist)
        db.flush()
    return wishlist


def ensure_guest_wishlist(db: Session, token_hash: str) -> Wishlist:
    wishlist = get_guest_wishlist(db, token_hash)
    if wishlist is None:
        wishlist = Wishlist(guest_token_hash=token_hash)
        db.add(wishlist)
        db.flush()
    return wishlist


def clear_merged_guest_cookie(response: Response) -> None:
    clear_guest_cookie(response)

from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.cookies import clear_guest_cookie
from app.core.database import get_db
from app.modules.auth.dependencies import get_optional_user
from app.modules.cart.identity import apply_guest_cookie, owner_from_request
from app.modules.cart.schemas import CartResponse
from app.modules.users.models import User
from app.modules.wishlist import service
from app.modules.wishlist.schemas import WishlistItemWrite, WishlistMoveToCart, WishlistResponse

router = APIRouter(prefix="/wishlist", tags=["wishlist"])


def _finish_wishlist(response: Response, owner, payload: WishlistResponse, user: User | None) -> WishlistResponse:
    if user and owner.guest_token_hash:
        clear_guest_cookie(response)
    else:
        apply_guest_cookie(response, owner)
    return payload


@router.get("", response_model=WishlistResponse)
def read_wishlist(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> WishlistResponse:
    owner = owner_from_request(request, user, create_guest=False)
    payload = service.get_wishlist(db, owner)
    return _finish_wishlist(response, owner, payload, user)


@router.post("/items", response_model=WishlistResponse)
def add_item(
    payload: WishlistItemWrite,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> WishlistResponse:
    owner = owner_from_request(request, user, create_guest=user is None)
    payload_out = service.add_wishlist_item(db, owner, payload.product_id)
    return _finish_wishlist(response, owner, payload_out, user)


@router.delete("/items/{product_id}", response_model=WishlistResponse)
def delete_item(
    product_id: UUID,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> WishlistResponse:
    owner = owner_from_request(request, user, create_guest=False)
    payload = service.remove_wishlist_item(db, owner, product_id)
    return _finish_wishlist(response, owner, payload, user)


@router.post("/items/{product_id}/move-to-cart", response_model=CartResponse)
def move_to_cart(
    product_id: UUID,
    payload: WishlistMoveToCart,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> CartResponse:
    owner = owner_from_request(request, user, create_guest=user is None)
    cart, _wishlist = service.move_wishlist_item_to_cart(db, owner, product_id, payload.variant_id, payload.quantity)
    if user and owner.guest_token_hash:
        clear_guest_cookie(response)
    else:
        apply_guest_cookie(response, owner)
    return cart

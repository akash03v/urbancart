from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.cookies import clear_guest_cookie
from app.core.database import get_db
from app.modules.auth.dependencies import get_optional_user
from app.modules.cart.identity import apply_guest_cookie, owner_from_request
from app.modules.cart.schemas import CartCouponWrite, CartItemUpdate, CartItemWrite, CartResponse
from app.modules.cart import service
from app.modules.users.models import User

router = APIRouter(prefix="/cart", tags=["cart"])


def _owner(request: Request, user: User | None, *, create_guest: bool):
    return owner_from_request(request, user, create_guest=create_guest)


def _finish(response: Response, owner, payload: CartResponse, *, merged: bool) -> CartResponse:
    if merged:
        clear_guest_cookie(response)
    else:
        apply_guest_cookie(response, owner)
    return payload


@router.get("", response_model=CartResponse)
def read_cart(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> CartResponse:
    owner = _owner(request, user, create_guest=False)
    payload = service.get_cart(db, owner)
    return _finish(response, owner, payload, merged=bool(user and owner.guest_token_hash))


@router.post("/items", response_model=CartResponse)
def add_item(
    payload: CartItemWrite,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> CartResponse:
    owner = _owner(request, user, create_guest=user is None)
    cart = service.add_cart_item(db, owner, payload.variant_id, payload.quantity)
    return _finish(response, owner, cart, merged=bool(user and owner.guest_token_hash))


@router.patch("/items/{item_id}", response_model=CartResponse)
def update_item(
    item_id: UUID,
    payload: CartItemUpdate,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> CartResponse:
    owner = _owner(request, user, create_guest=False)
    cart = service.update_cart_item(db, owner, item_id, payload.quantity)
    return _finish(response, owner, cart, merged=bool(user and owner.guest_token_hash))


@router.delete("/items/{item_id}", response_model=CartResponse)
def delete_item(
    item_id: UUID,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> CartResponse:
    owner = _owner(request, user, create_guest=False)
    cart = service.remove_cart_item(db, owner, item_id)
    return _finish(response, owner, cart, merged=bool(user and owner.guest_token_hash))


@router.delete("", response_model=CartResponse)
def empty_cart(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> CartResponse:
    owner = _owner(request, user, create_guest=False)
    cart = service.clear_cart(db, owner)
    return _finish(response, owner, cart, merged=bool(user and owner.guest_token_hash))


@router.post("/coupon", response_model=CartResponse)
def apply_coupon(
    payload: CartCouponWrite,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> CartResponse:
    owner = _owner(request, user, create_guest=False)
    cart = service.apply_cart_coupon(db, owner, payload.code)
    return _finish(response, owner, cart, merged=bool(user and owner.guest_token_hash))


@router.delete("/coupon", response_model=CartResponse)
def delete_coupon(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> CartResponse:
    owner = _owner(request, user, create_guest=False)
    cart = service.remove_cart_coupon(db, owner)
    return _finish(response, owner, cart, merged=bool(user and owner.guest_token_hash))

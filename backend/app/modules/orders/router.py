from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session

from app.common.pagination import pagination_params
from app.core.database import get_db
from app.modules.auth.dependencies import require_verified_email
from app.modules.orders import service
from app.modules.orders.schemas import (
    CancelOrderRequest,
    CheckoutPreview,
    CheckoutRequest,
    OrderDetail,
    OrderListResponse,
    StorefrontSettingsPublic,
)
from app.modules.users.models import User

router = APIRouter(tags=["orders"])


@router.get("/storefront/settings", response_model=StorefrontSettingsPublic)
def storefront_settings(db: Session = Depends(get_db)) -> StorefrontSettingsPublic:
    settings = service.get_admin_store_settings(db)
    return StorefrontSettingsPublic(
        shipping_fee_paise=settings.shipping_fee_paise,
        free_shipping_threshold_paise=settings.free_shipping_threshold_paise,
        returns_enabled=settings.returns_enabled,
        return_window_days=settings.return_window_days,
    )


@router.get("/checkout/preview", response_model=CheckoutPreview)
def checkout_preview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> CheckoutPreview:
    return service.preview_checkout(db, current_user)


@router.post("/checkout", response_model=OrderDetail, status_code=201)
def checkout(
    payload: CheckoutRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key", max_length=80),
) -> OrderDetail:
    return service.place_order(db, current_user, payload, idempotency_key)


@router.get("/orders", response_model=OrderListResponse)
def list_orders(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    current_user: User = Depends(require_verified_email),
) -> OrderListResponse:
    page, page_size = pagination
    return service.list_customer_orders(db, current_user, page=page, page_size=page_size)


@router.get("/orders/{order_number}", response_model=OrderDetail)
def read_order(
    order_number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> OrderDetail:
    return service.get_customer_order(db, current_user, order_number)


@router.post("/orders/{order_number}/cancel", response_model=OrderDetail)
def cancel_order(
    order_number: str,
    payload: CancelOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key", max_length=80),
) -> OrderDetail:
    return service.cancel_customer_order(db, current_user, order_number, payload, idempotency_key)


@router.post("/dev/orders/{order_number}/confirm-payment", response_model=OrderDetail)
def confirm_dev_payment(
    order_number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> OrderDetail:
    return service.confirm_dev_payment(db, current_user, order_number)

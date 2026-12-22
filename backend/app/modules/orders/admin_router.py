from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.pagination import pagination_params
from app.core.database import get_db
from app.modules.auth.dependencies import require_admin
from app.modules.orders import service
from app.modules.orders.schemas import (
    AdminFulfillmentUpdate,
    AdminOrderListResponse,
    CodCollectionRequest,
    OrderDetail,
    StoreSettingsPublic,
    StoreSettingsUpdate,
)
from app.modules.users.models import User

router = APIRouter(prefix="/admin", tags=["admin-orders"])


@router.get("/orders", response_model=AdminOrderListResponse)
def admin_orders(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    q: str | None = Query(default=None, max_length=120),
    status_filter: str | None = Query(default=None, alias="status", max_length=30),
    payment_status: str | None = Query(default=None, max_length=20),
    fulfillment_status: str | None = Query(default=None, max_length=20),
    is_test: bool | None = Query(default=None),
    sort: str | None = Query(default="newest", max_length=20),
    _admin: User = Depends(require_admin),
) -> AdminOrderListResponse:
    page, page_size = pagination
    return service.list_admin_orders(
        db,
        page=page,
        page_size=page_size,
        q=q,
        status_filter=status_filter,
        payment_status=payment_status,
        fulfillment_status=fulfillment_status,
        is_test=is_test,
        sort=sort,
    )


@router.get("/orders/{order_number}", response_model=OrderDetail)
def admin_order_detail(
    order_number: str,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> OrderDetail:
    return service.get_admin_order(db, order_number)


@router.patch("/orders/{order_number}/fulfillment", response_model=OrderDetail)
def admin_update_fulfillment(
    order_number: str,
    payload: AdminFulfillmentUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> OrderDetail:
    return service.update_admin_fulfillment(db, admin, order_number, payload)


@router.post("/orders/{order_number}/cod-collection", response_model=OrderDetail)
def admin_collect_cod(
    order_number: str,
    payload: CodCollectionRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> OrderDetail:
    return service.collect_cod_payment(db, admin, order_number, payload)


@router.get("/store/settings", response_model=StoreSettingsPublic)
def admin_store_settings(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> StoreSettingsPublic:
    return service.get_admin_store_settings(db)


@router.patch("/store/settings", response_model=StoreSettingsPublic)
def admin_update_store_settings(
    payload: StoreSettingsUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> StoreSettingsPublic:
    return service.update_admin_store_settings(db, payload)

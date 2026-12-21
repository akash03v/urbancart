from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from app.common.pagination import pagination_params
from app.core.database import get_db
from app.modules.admin import service
from app.modules.admin.schemas import (
    AdminCategory,
    AdminCategoryListResponse,
    AdminCustomerDetail,
    AdminCustomerListResponse,
    AdminProductDetail,
    AdminProductListResponse,
    AdminProductWrite,
    CategoryUpdate,
    CategoryWrite,
    DashboardSummary,
    ImageOrderUpdate,
    ImageUpdate,
    InventoryItem,
    InventoryListResponse,
    InventoryMovementListResponse,
    InventorySettings,
    InventorySettingsUpdate,
    InventorySummary,
    StockAdjustment,
)
from app.modules.auth.dependencies import require_admin
from app.modules.coupons.schemas import CouponAdmin, CouponListResponse, CouponUpdate, CouponWrite
from app.modules.coupons import service as coupon_service
from app.modules.users.models import User
from app.modules.users.schemas import UserPublic, serialize_user

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/session", response_model=UserPublic)
def admin_session(current_admin: User = Depends(require_admin)) -> UserPublic:
    return serialize_user(current_admin)


@router.get("/dashboard", response_model=DashboardSummary)
def admin_dashboard(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> DashboardSummary:
    return service.get_dashboard_summary(db)


@router.get("/categories", response_model=AdminCategoryListResponse)
def admin_categories(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> AdminCategoryListResponse:
    return service.list_admin_categories(db)


@router.post("/categories", response_model=AdminCategory, status_code=201)
def admin_create_category(
    payload: CategoryWrite,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> AdminCategory:
    return service.create_category(db, payload)


@router.patch("/categories/{category_id}", response_model=AdminCategory)
def admin_update_category(
    category_id: UUID,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> AdminCategory:
    return service.update_category(db, category_id, payload)


@router.delete("/categories/{category_id}", status_code=204)
def admin_delete_category(
    category_id: UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> None:
    service.delete_category(db, category_id)


@router.get("/products", response_model=AdminProductListResponse)
def admin_products(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    q: str | None = Query(default=None, max_length=120),
    category_id: UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status", max_length=20),
    _admin: User = Depends(require_admin),
) -> AdminProductListResponse:
    page, page_size = pagination
    return service.list_admin_products(
        db,
        q=q,
        category_id=category_id,
        status_filter=status_filter,
        page=page,
        page_size=page_size,
    )


@router.post("/products", response_model=AdminProductDetail, status_code=201)
def admin_create_product(
    payload: AdminProductWrite,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminProductDetail:
    return service.create_product(db, payload, admin.id)


@router.get("/products/{product_id}", response_model=AdminProductDetail)
def admin_get_product(
    product_id: UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> AdminProductDetail:
    return service.get_admin_product(db, product_id)


@router.patch("/products/{product_id}", response_model=AdminProductDetail)
def admin_update_product(
    product_id: UUID,
    payload: AdminProductWrite,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminProductDetail:
    return service.update_product(db, product_id, payload, admin.id)


@router.post("/products/{product_id}/archive", response_model=AdminProductDetail)
def admin_archive_product(
    product_id: UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> AdminProductDetail:
    return service.archive_product(db, product_id)


@router.post("/products/{product_id}/restore", response_model=AdminProductDetail)
def admin_restore_product(
    product_id: UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> AdminProductDetail:
    return service.restore_product(db, product_id)


@router.post("/products/{product_id}/images", response_model=AdminProductDetail, status_code=201)
async def admin_add_product_image(
    product_id: UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
    file: UploadFile = File(...),
    alt_text: str = Form(...),
    view_kind: str = Form(default="front"),
) -> AdminProductDetail:
    return await service.add_product_image(db, product_id, file, alt_text=alt_text, view_kind=view_kind)


@router.patch("/products/{product_id}/images/order", response_model=AdminProductDetail)
def admin_reorder_product_images(
    product_id: UUID,
    payload: ImageOrderUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> AdminProductDetail:
    return service.reorder_product_images(db, product_id, payload)


@router.patch("/products/{product_id}/images/{image_id}", response_model=AdminProductDetail)
def admin_update_product_image(
    product_id: UUID,
    image_id: UUID,
    payload: ImageUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> AdminProductDetail:
    return service.update_product_image(db, product_id, image_id, payload)


@router.post("/products/{product_id}/images/{image_id}/replace", response_model=AdminProductDetail)
async def admin_replace_product_image(
    product_id: UUID,
    image_id: UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
    file: UploadFile = File(...),
) -> AdminProductDetail:
    return await service.replace_product_image(db, product_id, image_id, file)


@router.delete("/products/{product_id}/images/{image_id}", response_model=AdminProductDetail)
def admin_delete_product_image(
    product_id: UUID,
    image_id: UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> AdminProductDetail:
    return service.delete_product_image(db, product_id, image_id)


@router.get("/inventory/summary", response_model=InventorySummary)
def admin_inventory_summary(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> InventorySummary:
    return service.get_inventory_summary(db)


@router.get("/inventory/movements", response_model=InventoryMovementListResponse)
def admin_inventory_movements(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    variant_id: UUID | None = Query(default=None),
    _admin: User = Depends(require_admin),
) -> InventoryMovementListResponse:
    page, page_size = pagination
    return service.list_inventory_movements(db, variant_id=variant_id, page=page, page_size=page_size)


@router.patch("/inventory/settings", response_model=InventorySettings)
def admin_inventory_settings(
    payload: InventorySettingsUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> InventorySettings:
    threshold = service.save_low_stock_threshold(db, payload.low_stock_threshold)
    return InventorySettings(low_stock_threshold=threshold)


@router.get("/inventory", response_model=InventoryListResponse)
def admin_inventory(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    q: str | None = Query(default=None, max_length=120),
    low_stock: bool | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status", max_length=20),
    stock_status: str | None = Query(default=None, max_length=20),
    _admin: User = Depends(require_admin),
) -> InventoryListResponse:
    page, page_size = pagination
    return service.list_inventory(
        db,
        q=q,
        low_stock=low_stock,
        page=page,
        page_size=page_size,
        status_filter=status_filter,
        stock_status=stock_status,
    )


@router.post("/inventory/variants/{variant_id}/adjust", response_model=InventoryItem)
def admin_adjust_inventory(
    variant_id: UUID,
    payload: StockAdjustment,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> InventoryItem:
    return service.adjust_inventory(db, variant_id, payload, admin.id)


@router.get("/customers", response_model=AdminCustomerListResponse)
def admin_customers(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    q: str | None = Query(default=None, max_length=120),
    email_verified: bool | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    sort: str | None = Query(default="newest", max_length=20),
    _admin: User = Depends(require_admin),
) -> AdminCustomerListResponse:
    page, page_size = pagination
    return service.list_customers(
        db,
        q=q,
        email_verified=email_verified,
        is_active=is_active,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/customers/{customer_id}", response_model=AdminCustomerDetail)
def admin_customer_detail(
    customer_id: UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> AdminCustomerDetail:
    return service.get_customer(db, customer_id)


@router.get("/coupons", response_model=CouponListResponse)
def admin_coupons(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    q: str | None = Query(default=None, max_length=40),
    is_active: bool | None = Query(default=None),
    _admin: User = Depends(require_admin),
) -> CouponListResponse:
    page, page_size = pagination
    return coupon_service.list_coupons(db, page=page, page_size=page_size, q=q, is_active=is_active)


@router.post("/coupons", response_model=CouponAdmin, status_code=201)
def admin_create_coupon(
    payload: CouponWrite,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> CouponAdmin:
    return coupon_service.create_coupon(db, payload)


@router.get("/coupons/{coupon_id}", response_model=CouponAdmin)
def admin_coupon_detail(
    coupon_id: UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> CouponAdmin:
    return coupon_service.get_coupon(db, coupon_id)


@router.patch("/coupons/{coupon_id}", response_model=CouponAdmin)
def admin_update_coupon(
    coupon_id: UUID,
    payload: CouponUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> CouponAdmin:
    return coupon_service.update_coupon(db, coupon_id, payload)

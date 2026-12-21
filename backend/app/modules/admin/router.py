from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from app.common.pagination import pagination_params
from app.core.database import get_db
from app.modules.admin import service
from app.modules.admin.schemas import (
    AdminCategory,
    AdminCategoryListResponse,
    AdminProductDetail,
    AdminProductListResponse,
    AdminProductWrite,
    CategoryUpdate,
    CategoryWrite,
    DashboardSummary,
    ImageOrderUpdate,
    ImageUpdate,
    InventoryListResponse,
)
from app.modules.auth.dependencies import require_admin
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
    _admin: User = Depends(require_admin),
) -> AdminProductDetail:
    return service.create_product(db, payload)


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
    _admin: User = Depends(require_admin),
) -> AdminProductDetail:
    return service.update_product(db, product_id, payload)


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


@router.get("/inventory", response_model=InventoryListResponse)
def admin_inventory(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    q: str | None = Query(default=None, max_length=120),
    low_stock: bool | None = Query(default=None),
    _admin: User = Depends(require_admin),
) -> InventoryListResponse:
    page, page_size = pagination
    return service.list_inventory(db, q=q, low_stock=low_stock, page=page, page_size=page_size)

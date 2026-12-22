from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.pagination import pagination_params
from app.core.database import get_db
from app.modules.auth.dependencies import require_admin
from app.modules.reviews import service
from app.modules.reviews.schemas import AdminReviewUpdate, ReviewListResponse, ReviewPublic
from app.modules.users.models import User

router = APIRouter(prefix="/admin", tags=["admin-reviews"])


@router.get("/reviews", response_model=ReviewListResponse)
def admin_reviews(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    visible: bool | None = Query(default=None),
    _admin: User = Depends(require_admin),
) -> ReviewListResponse:
    page, page_size = pagination
    return service.list_admin_reviews(db, page=page, page_size=page_size, visible=visible)


@router.patch("/reviews/{review_id}", response_model=ReviewPublic)
def admin_moderate_review(
    review_id: UUID,
    payload: AdminReviewUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> ReviewPublic:
    return service.moderate_review(db, review_id, payload)

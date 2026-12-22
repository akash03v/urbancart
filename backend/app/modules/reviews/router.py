from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.pagination import pagination_params
from app.core.database import get_db
from app.modules.auth.dependencies import get_optional_user, require_verified_email
from app.modules.reviews import service
from app.modules.reviews.schemas import ReviewListResponse, ReviewPublic, ReviewUpdate, ReviewWrite
from app.modules.users.models import User

router = APIRouter(tags=["reviews"])


@router.get("/products/{slug}/reviews", response_model=ReviewListResponse)
def product_reviews(
    slug: str,
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    sort: str = Query(default="newest", max_length=20),
    current_user: User | None = Depends(get_optional_user),
) -> ReviewListResponse:
    page, page_size = pagination
    return service.list_product_reviews(
        db,
        slug,
        page=page,
        page_size=page_size,
        sort=sort,
        viewer_id=current_user.id if current_user else None,
    )


@router.post("/products/{slug}/reviews", response_model=ReviewPublic, status_code=201)
def create_product_review(
    slug: str,
    payload: ReviewWrite,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> ReviewPublic:
    return service.create_review(db, current_user, slug, payload)


@router.get("/users/me/reviews", response_model=list[ReviewPublic])
def my_reviews(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> list[ReviewPublic]:
    return service.list_my_reviews(db, current_user)


@router.patch("/reviews/{review_id}", response_model=ReviewPublic)
def edit_review(
    review_id: UUID,
    payload: ReviewUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> ReviewPublic:
    return service.update_review(db, current_user, review_id, payload)


@router.delete("/reviews/{review_id}", status_code=204)
def remove_review(
    review_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> None:
    service.delete_review(db, current_user, review_id)

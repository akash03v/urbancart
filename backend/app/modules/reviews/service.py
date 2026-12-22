from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.common.errors import error_body
from app.modules.catalog.models import Product
from app.modules.orders.models import Order
from app.modules.reviews.models import Review
from app.modules.reviews.schemas import (
    AdminReviewUpdate,
    ReviewEligibility,
    ReviewListResponse,
    ReviewPublic,
    ReviewUpdate,
    ReviewWrite,
)
from app.modules.users.models import User


def _error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def _serialize(review: Review, *, viewer_id: UUID | None = None) -> ReviewPublic:
    return ReviewPublic(
        id=review.id,
        product_id=review.product_id,
        product_slug=review.product.slug if review.product else "",
        product_name=review.product.name if review.product else "",
        order_id=review.order_id,
        rating=review.rating,
        title=review.title,
        body=review.body,
        author_name=review.user.full_name if review.user else "Customer",
        verified_purchase=True,
        is_visible=review.is_visible,
        created_at=review.created_at,
        updated_at=review.updated_at,
        mine=viewer_id is not None and review.user_id == viewer_id,
    )


def rating_summary(db: Session, product_id: UUID) -> tuple[float, int, dict[str, int]]:
    rows = db.execute(
        select(Review.rating, func.count())
        .where(Review.product_id == product_id, Review.is_visible.is_(True))
        .group_by(Review.rating)
    ).all()
    distribution = {str(star): 0 for star in range(1, 6)}
    total = 0
    weighted = 0
    for rating, count in rows:
        distribution[str(rating)] = int(count)
        total += int(count)
        weighted += int(rating) * int(count)
    average = round(weighted / total, 2) if total else 0.0
    return average, total, distribution


def list_product_reviews(
    db: Session,
    slug: str,
    *,
    page: int,
    page_size: int,
    sort: str,
    viewer_id: UUID | None = None,
) -> ReviewListResponse:
    product = db.scalar(select(Product).where(Product.slug == slug, Product.status == "active"))
    if product is None:
        raise _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Product not found.")
    sort_map = {
        "newest": Review.created_at.desc(),
        "oldest": Review.created_at.asc(),
        "highest": Review.rating.desc(),
        "lowest": Review.rating.asc(),
    }
    query = (
        select(Review)
        .options(selectinload(Review.user), selectinload(Review.product))
        .where(Review.product_id == product.id, Review.is_visible.is_(True))
        .order_by(sort_map.get(sort, Review.created_at.desc()), Review.created_at.desc())
    )
    total = db.scalar(select(func.count()).select_from(Review).where(Review.product_id == product.id, Review.is_visible.is_(True))) or 0
    items = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    average, count, distribution = rating_summary(db, product.id)
    return ReviewListResponse(
        items=[_serialize(item, viewer_id=viewer_id) for item in items],
        page=page,
        page_size=page_size,
        total=int(total),
        average_rating=average,
        rating_count=count,
        distribution=distribution,
    )


def _eligible_order(db: Session, user: User, order_id: UUID, product_id: UUID) -> Order:
    order = db.scalar(
        select(Order).options(selectinload(Order.items)).where(Order.id == order_id, Order.user_id == user.id)
    )
    if order is None:
        raise _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    if order.status != "delivered":
        raise _error(status.HTTP_400_BAD_REQUEST, "REVIEW_NOT_ELIGIBLE", "Reviews are allowed only after delivery.")
    if not any(item.product_id == product_id for item in order.items):
        raise _error(status.HTTP_400_BAD_REQUEST, "REVIEW_NOT_ELIGIBLE", "You can review only products from a delivered order.")
    return order


def create_review(db: Session, user: User, slug: str, payload: ReviewWrite) -> ReviewPublic:
    if not user.email_verified:
        raise _error(status.HTTP_403_FORBIDDEN, "EMAIL_NOT_VERIFIED", "Verify your email before writing a review.")
    product = db.scalar(select(Product).where(Product.slug == slug, Product.status == "active"))
    if product is None:
        raise _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Product not found.")
    _eligible_order(db, user, payload.order_id, product.id)
    existing = db.scalar(select(Review).where(Review.user_id == user.id, Review.product_id == product.id))
    if existing is not None:
        raise _error(status.HTTP_409_CONFLICT, "REVIEW_EXISTS", "You have already reviewed this product.")
    review = Review(
        user_id=user.id,
        product_id=product.id,
        order_id=payload.order_id,
        rating=payload.rating,
        title=payload.title,
        body=payload.body or "",
        is_visible=True,
    )
    db.add(review)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _error(status.HTTP_409_CONFLICT, "REVIEW_EXISTS", "You have already reviewed this product.") from exc
    loaded = db.scalar(select(Review).options(selectinload(Review.user), selectinload(Review.product)).where(Review.id == review.id))
    assert loaded is not None
    return _serialize(loaded, viewer_id=user.id)


def update_review(db: Session, user: User, review_id: UUID, payload: ReviewUpdate) -> ReviewPublic:
    review = db.scalar(select(Review).options(selectinload(Review.user), selectinload(Review.product)).where(Review.id == review_id))
    if review is None or review.user_id != user.id:
        raise _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Review not found.")
    data = payload.model_dump(exclude_unset=True)
    if "body" in data and not data["body"]:
        raise _error(status.HTTP_400_BAD_REQUEST, "REVIEW_INVALID", "Write a review before saving.")
    for field, value in data.items():
        setattr(review, field, value)
    db.commit()
    db.refresh(review)
    return _serialize(review, viewer_id=user.id)


def delete_review(db: Session, user: User, review_id: UUID) -> None:
    review = db.get(Review, review_id)
    if review is None or review.user_id != user.id:
        raise _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Review not found.")
    db.delete(review)
    db.commit()


def list_my_reviews(db: Session, user: User) -> list[ReviewPublic]:
    items = db.scalars(
        select(Review)
        .options(selectinload(Review.user), selectinload(Review.product))
        .where(Review.user_id == user.id)
        .order_by(Review.created_at.desc())
    ).all()
    return [_serialize(item, viewer_id=user.id) for item in items]


def eligibility_for_order(db: Session, user: User, order: Order) -> list[ReviewEligibility]:
    existing = {
        item.product_id: item.id
        for item in db.scalars(select(Review).where(Review.user_id == user.id)).all()
    }
    seen: set[UUID] = set()
    result: list[ReviewEligibility] = []
    for item in order.items:
        if item.product_id is None or item.product_id in seen:
            continue
        seen.add(item.product_id)
        result.append(
            ReviewEligibility(
                product_id=item.product_id,
                product_slug=item.product_slug,
                order_id=order.id,
                can_review=order.status == "delivered" and item.product_id not in existing,
                existing_review_id=existing.get(item.product_id),
            )
        )
    return result


def list_admin_reviews(db: Session, *, page: int, page_size: int, visible: bool | None) -> ReviewListResponse:
    filters = []
    if visible is not None:
        filters.append(Review.is_visible.is_(visible))
    query = select(Review).options(selectinload(Review.user), selectinload(Review.product)).order_by(Review.created_at.desc())
    count_query = select(func.count()).select_from(Review)
    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)
    total = db.scalar(count_query) or 0
    items = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    return ReviewListResponse(
        items=[_serialize(item) for item in items],
        page=page,
        page_size=page_size,
        total=int(total),
        average_rating=0,
        rating_count=int(total),
        distribution={str(star): 0 for star in range(1, 6)},
    )


def moderate_review(db: Session, review_id: UUID, payload: AdminReviewUpdate) -> ReviewPublic:
    review = db.scalar(select(Review).options(selectinload(Review.user), selectinload(Review.product)).where(Review.id == review_id))
    if review is None:
        raise _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Review not found.")
    review.is_visible = payload.is_visible
    db.commit()
    db.refresh(review)
    return _serialize(review)

from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.common.errors import error_body
from app.modules.coupons.models import Coupon, CouponRedemption
from app.modules.coupons.schemas import CouponAdmin, CouponListResponse, CouponPreview, CouponUpdate, CouponWrite


def _http_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def round_half_up_paise(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def calculate_discount_paise(coupon: Coupon, subtotal_paise: int) -> int:
    if coupon.discount_type == "percent":
        discount = round_half_up_paise(Decimal(subtotal_paise) * Decimal(coupon.percent_off or 0) / Decimal(100))
        if coupon.max_discount_paise is not None:
            discount = min(discount, coupon.max_discount_paise)
    else:
        discount = int(coupon.amount_off_paise or 0)
    return min(discount, subtotal_paise)


def get_coupon_by_code(db: Session, code: str) -> Coupon | None:
    return db.scalar(select(Coupon).where(Coupon.code == code.strip().upper()))


def reserved_coupon_uses(db: Session, coupon_id: UUID, user_id: UUID | None = None) -> int:
    query = select(func.count()).select_from(CouponRedemption).where(
        CouponRedemption.coupon_id == coupon_id,
        CouponRedemption.status == "reserved",
    )
    if user_id is not None:
        query = query.where(CouponRedemption.user_id == user_id)
    return db.scalar(query) or 0


def redeemed_coupon_uses_for_user(db: Session, coupon_id: UUID, user_id: UUID) -> int:
    return (
        db.scalar(
            select(func.count()).select_from(CouponRedemption).where(
                CouponRedemption.coupon_id == coupon_id,
                CouponRedemption.user_id == user_id,
                CouponRedemption.status.in_(("reserved", "redeemed")),
            )
        )
        or 0
    )


def evaluate_coupon(
    db: Session,
    code: str,
    subtotal_paise: int,
    *,
    now: datetime | None = None,
    user_id: UUID | None = None,
    lock: bool = False,
) -> Coupon:
    if subtotal_paise <= 0:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "CART_EMPTY", "Add items to your bag before applying a coupon.")

    query = select(Coupon).where(Coupon.code == code.strip().upper())
    if lock:
        query = query.with_for_update()
    coupon = db.scalar(query)
    if coupon is None or not coupon.is_active:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "COUPON_INVALID", "This coupon cannot be applied.")

    current = now or datetime.now(UTC)
    starts_at = coupon.starts_at if coupon.starts_at.tzinfo else coupon.starts_at.replace(tzinfo=UTC)
    ends_at = coupon.ends_at if coupon.ends_at.tzinfo else coupon.ends_at.replace(tzinfo=UTC)
    if current < starts_at:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "COUPON_INVALID", "This coupon cannot be applied.")
    if current >= ends_at:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "COUPON_EXPIRED", "This coupon has expired.")
    reserved = reserved_coupon_uses(db, coupon.id)
    if coupon.usage_limit is not None and coupon.times_used + reserved >= coupon.usage_limit:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "COUPON_USAGE_LIMIT", "This coupon has reached its usage limit.")
    if user_id is not None and redeemed_coupon_uses_for_user(db, coupon.id, user_id) >= coupon.per_user_limit:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "COUPON_USAGE_LIMIT", "You have already used this coupon.")
    if subtotal_paise < coupon.min_order_paise:
        raise _http_error(
            status.HTTP_400_BAD_REQUEST,
            "COUPON_MIN_ORDER",
            "This bag does not meet the coupon minimum purchase amount.",
        )
    return coupon


def preview_coupon(db: Session, code: str, subtotal_paise: int, *, user_id: UUID | None = None) -> CouponPreview:
    coupon = evaluate_coupon(db, code, subtotal_paise, user_id=user_id)
    discount = calculate_discount_paise(coupon, subtotal_paise)
    return CouponPreview(
        code=coupon.code,
        discount_paise=discount,
        subtotal_paise=subtotal_paise,
        total_paise=subtotal_paise - discount,
        description=coupon.description,
    )


def serialize_coupon(coupon: Coupon) -> CouponAdmin:
    return CouponAdmin(
        id=coupon.id,
        code=coupon.code,
        description=coupon.description,
        discount_type=coupon.discount_type,
        percent_off=coupon.percent_off,
        amount_off_paise=coupon.amount_off_paise,
        max_discount_paise=coupon.max_discount_paise,
        min_order_paise=coupon.min_order_paise,
        starts_at=coupon.starts_at,
        ends_at=coupon.ends_at,
        usage_limit=coupon.usage_limit,
        per_user_limit=coupon.per_user_limit,
        times_used=coupon.times_used,
        is_active=coupon.is_active,
        created_at=coupon.created_at,
        updated_at=coupon.updated_at,
    )


def _validate_discount_fields(discount_type: str, percent_off: int | None, amount_off_paise: int | None, max_discount_paise: int | None) -> None:
    if discount_type == "percent":
        if percent_off is None:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "INVALID_COUPON", "Percentage coupons need a percent value.")
        if amount_off_paise is not None:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "INVALID_COUPON", "Percentage coupons cannot set a fixed amount.")
    else:
        if amount_off_paise is None:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "INVALID_COUPON", "Fixed coupons need an amount in paise.")
        if percent_off is not None:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "INVALID_COUPON", "Fixed coupons cannot set a percent value.")
        if max_discount_paise is not None:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "INVALID_COUPON", "A maximum discount applies only to percentage coupons.")


def _ensure_window(starts_at: datetime, ends_at: datetime) -> None:
    if ends_at <= starts_at:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "INVALID_COUPON", "The coupon end time must be after the start time.")


def list_coupons(db: Session, *, page: int, page_size: int, q: str | None = None, is_active: bool | None = None) -> CouponListResponse:
    query = select(Coupon)
    count_query = select(func.count()).select_from(Coupon)
    if q:
        pattern = f"%{q.strip().upper()}%"
        query = query.where(Coupon.code.ilike(pattern))
        count_query = count_query.where(Coupon.code.ilike(pattern))
    if is_active is not None:
        query = query.where(Coupon.is_active.is_(is_active))
        count_query = count_query.where(Coupon.is_active.is_(is_active))
    total = db.scalar(count_query) or 0
    items = db.scalars(query.order_by(Coupon.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return CouponListResponse(items=[serialize_coupon(item) for item in items], page=page, page_size=page_size, total=total)


def get_coupon(db: Session, coupon_id: UUID) -> CouponAdmin:
    coupon = db.get(Coupon, coupon_id)
    if coupon is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Coupon not found.")
    return serialize_coupon(coupon)


def create_coupon(db: Session, payload: CouponWrite) -> CouponAdmin:
    _validate_discount_fields(payload.discount_type, payload.percent_off, payload.amount_off_paise, payload.max_discount_paise)
    _ensure_window(payload.starts_at, payload.ends_at)
    coupon = Coupon(
        code=payload.code,
        description=payload.description,
        discount_type=payload.discount_type,
        percent_off=payload.percent_off if payload.discount_type == "percent" else None,
        amount_off_paise=payload.amount_off_paise if payload.discount_type == "fixed_paise" else None,
        max_discount_paise=payload.max_discount_paise if payload.discount_type == "percent" else None,
        min_order_paise=payload.min_order_paise,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        usage_limit=payload.usage_limit,
        per_user_limit=payload.per_user_limit,
        is_active=payload.is_active,
    )
    db.add(coupon)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _http_error(status.HTTP_409_CONFLICT, "COUPON_CODE_TAKEN", "That coupon code is already in use.") from exc
    db.refresh(coupon)
    return serialize_coupon(coupon)


def update_coupon(db: Session, coupon_id: UUID, payload: CouponUpdate) -> CouponAdmin:
    coupon = db.get(Coupon, coupon_id)
    if coupon is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Coupon not found.")

    data = payload.model_dump(exclude_unset=True)
    if "code" in data and data["code"]:
        coupon.code = data["code"]
    if "description" in data:
        coupon.description = data["description"]
    if "discount_type" in data and data["discount_type"]:
        coupon.discount_type = data["discount_type"]
    if "percent_off" in data:
        coupon.percent_off = data["percent_off"]
    if "amount_off_paise" in data:
        coupon.amount_off_paise = data["amount_off_paise"]
    if "max_discount_paise" in data:
        coupon.max_discount_paise = data["max_discount_paise"]
    if "min_order_paise" in data and data["min_order_paise"] is not None:
        coupon.min_order_paise = data["min_order_paise"]
    if "starts_at" in data and data["starts_at"] is not None:
        coupon.starts_at = data["starts_at"]
    if "ends_at" in data and data["ends_at"] is not None:
        coupon.ends_at = data["ends_at"]
    if "usage_limit" in data:
        coupon.usage_limit = data["usage_limit"]
    if "per_user_limit" in data and data["per_user_limit"] is not None:
        coupon.per_user_limit = data["per_user_limit"]
    if "is_active" in data and data["is_active"] is not None:
        coupon.is_active = data["is_active"]

    if coupon.discount_type == "percent":
        coupon.amount_off_paise = None
    else:
        coupon.percent_off = None
        coupon.max_discount_paise = None

    _validate_discount_fields(coupon.discount_type, coupon.percent_off, coupon.amount_off_paise, coupon.max_discount_paise)
    _ensure_window(coupon.starts_at, coupon.ends_at)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _http_error(status.HTTP_409_CONFLICT, "COUPON_CODE_TAKEN", "That coupon code is already in use.") from exc
    db.refresh(coupon)
    return serialize_coupon(coupon)

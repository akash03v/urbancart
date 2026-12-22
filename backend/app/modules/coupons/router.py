from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import get_optional_user
from app.modules.cart.identity import owner_from_request
from app.modules.cart.service import get_cart
from app.modules.coupons.schemas import CouponPreview, CouponValidateRequest
from app.modules.coupons.service import preview_coupon
from app.modules.users.models import User

router = APIRouter(prefix="/coupons", tags=["coupons"])


@router.post("/validate", response_model=CouponPreview)
def validate_coupon(
    payload: CouponValidateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> CouponPreview:
    owner = owner_from_request(request, user, create_guest=False)
    cart = get_cart(db, owner)
    return preview_coupon(db, payload.code, cart.subtotal_paise, user_id=user.id if user is not None else None)

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.common.errors import error_body
from app.core.database import get_db
from app.modules.auth.dependencies import require_verified_email
from app.modules.orders.service import _load_order, get_customer_order
from app.modules.receipts.pdf import build_receipt_pdf
from app.modules.users.models import User

router = APIRouter(tags=["receipts"])


@router.get("/orders/{order_number}/receipt")
def download_receipt(
    order_number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> Response:
    detail = get_customer_order(db, current_user, order_number)
    order = _load_order(db, order_number=detail.order_number)
    if order is None or order.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=error_body("NOT_FOUND", "Order not found."))
    pdf = build_receipt_pdf(order)
    filename = f"{order.order_number}-demo-receipt.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

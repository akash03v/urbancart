from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import require_admin, require_verified_email
from app.modules.orders.schemas import OrderDetail
from app.modules.payments import service
from app.modules.payments.schemas import AdminRefundRequest, PaymentFailureRequest, PaymentStartResponse, PaymentVerifyRequest
from app.modules.users.models import User

router = APIRouter(tags=["payments"])


@router.post("/orders/{order_number}/pay", response_model=PaymentStartResponse)
def start_order_payment(
    order_number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> PaymentStartResponse:
    return service.start_payment(db, current_user, order_number)


@router.post("/orders/{order_number}/retry-payment", response_model=PaymentStartResponse)
def retry_order_payment(
    order_number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> PaymentStartResponse:
    return service.start_payment(db, current_user, order_number)


@router.post("/payments/verify", response_model=OrderDetail)
def verify_order_payment(
    payload: PaymentVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> OrderDetail:
    return service.verify_payment(db, current_user, payload)


@router.post("/payments/failure", response_model=OrderDetail)
def record_order_payment_failure(
    payload: PaymentFailureRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> OrderDetail:
    return service.record_payment_failure(db, current_user, payload)


@router.post("/orders/{order_number}/reconcile-payment", response_model=OrderDetail)
def reconcile_customer_payment(
    order_number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> OrderDetail:
    return service.reconcile_order_number(db, current_user, order_number)


@router.post("/payments/webhook/razorpay")
async def razorpay_webhook(
    request: Request,
    db: Session = Depends(get_db),
    x_razorpay_signature: str | None = Header(default=None, alias="X-Razorpay-Signature"),
    x_razorpay_event_id: str | None = Header(default=None, alias="X-Razorpay-Event-Id"),
) -> dict[str, str]:
    raw_body = await request.body()
    return service.process_webhook(db, raw_body=raw_body, signature=x_razorpay_signature, event_id=x_razorpay_event_id)


@router.post("/admin/orders/{order_number}/refunds", response_model=OrderDetail)
def admin_refund_order(
    order_number: str,
    payload: AdminRefundRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key", max_length=80),
) -> OrderDetail:
    return service.request_admin_refund(db, admin, order_number, payload, idempotency_key)


@router.post("/admin/orders/{order_number}/reconcile-payment", response_model=OrderDetail)
def admin_reconcile_payment(
    order_number: str,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> OrderDetail:
    return service.reconcile_order_number(db, None, order_number, admin=True)


@router.post("/admin/payments/reconcile")
def admin_reconcile_pending(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> dict[str, int]:
    return service.reconcile_pending_orders(db)

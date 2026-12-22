from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.common.errors import error_body
from app.core.config import get_settings
from app.modules.orders.models import Order
from app.modules.orders.schemas import OrderDetail
from app.modules.orders.service import (
    _load_order,
    apply_captured_payment,
    expire_stale_reservations,
    serialize_order,
)
from app.modules.payments.gateway import get_gateway, razorpay_ready, require_razorpay_ready
from app.modules.payments.models import Payment, PaymentAuditEvent, PaymentRefund, PaymentWebhookEvent
from app.modules.payments.schemas import (
    AdminRefundRequest,
    PaymentFailureRequest,
    PaymentStartResponse,
    PaymentVerifyRequest,
)
from app.modules.users.models import User

HANDLED_WEBHOOK_EVENTS = {
    "payment.authorized",
    "payment.captured",
    "payment.failed",
    "order.paid",
    "refund.created",
    "refund.processed",
    "refund.failed",
    "refund.speed_changed",
}


def _http_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def _now() -> datetime:
    return datetime.now(UTC)


def _audit(
    db: Session,
    order: Order,
    *,
    action: str,
    actor_user_id: UUID | None = None,
    payment_id: UUID | None = None,
    refund_id: UUID | None = None,
    amount_paise: int | None = None,
    note: str | None = None,
) -> None:
    db.add(
        PaymentAuditEvent(
            order_id=order.id,
            payment_id=payment_id,
            refund_id=refund_id,
            actor_user_id=actor_user_id,
            action=action,
            amount_paise=amount_paise,
            note=note,
        )
    )


def _latest_open_payment(order: Order) -> Payment | None:
    captured = next((item for item in order.payments if item.status == "captured"), None)
    if captured is not None:
        return captured
    open_rows = [item for item in order.payments if item.status in {"created", "authorized"}]
    if open_rows:
        return sorted(open_rows, key=lambda item: item.created_at)[-1]
    if order.payments:
        return sorted(order.payments, key=lambda item: item.created_at)[-1]
    return None


def _payment_by_razorpay_order(db: Session, razorpay_order_id: str) -> Payment | None:
    return db.scalar(select(Payment).where(Payment.razorpay_order_id == razorpay_order_id))


def start_payment(db: Session, user: User, order_number: str) -> PaymentStartResponse:
    expire_stale_reservations(db)
    order = _load_order(db, order_number=order_number, lock=True)
    if order is None or order.user_id != user.id:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    if order.payment_method == "cod":
        raise _http_error(status.HTTP_400_BAD_REQUEST, "COD_NOT_PAYABLE", "Cash on Delivery orders are collected on delivery.")
    settings = require_razorpay_ready()
    if order.payment_status == "paid" and order.status != "cancelled":
        raise _http_error(status.HTTP_409_CONFLICT, "PAYMENT_ALREADY_CAPTURED", "This order is already paid.")
    if order.status != "pending_payment" or order.payment_status not in {"pending", "failed"}:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "PAYMENT_NOT_PENDING", "This order is not awaiting payment.")

    payment = _latest_open_payment(order)
    if payment is None:
        payment = Payment(
            order_id=order.id,
            provider="razorpay",
            status="created",
            amount_paise=order.total_paise,
            currency="INR",
            is_test=settings.razorpay_is_test_mode,
        )
        db.add(payment)
        db.flush()
    elif payment.status == "failed":
        payment = Payment(
            order_id=order.id,
            provider="razorpay",
            status="created",
            amount_paise=order.total_paise,
            currency="INR",
            is_test=settings.razorpay_is_test_mode,
        )
        db.add(payment)
        db.flush()

    if payment.amount_paise != order.total_paise or payment.currency != "INR":
        raise _http_error(status.HTTP_409_CONFLICT, "PAYMENT_AMOUNT_MISMATCH", "The payable amount does not match this order.")

    gateway = get_gateway()
    if payment.razorpay_order_id:
        captured = _captured_remote_payment(gateway, payment.razorpay_order_id, order.total_paise)
        if captured is not None:
            apply_captured_payment(
                db,
                order,
                payment=payment,
                remote_payment=captured,
                signature=None,
                user_id=user.id,
            )
            raise _http_error(status.HTTP_409_CONFLICT, "PAYMENT_ALREADY_CAPTURED", "This order is already paid.")
    else:
        attempt = len(order.payments)
        remote = gateway.create_order(
            {
                "amount": order.total_paise,
                "currency": "INR",
                "receipt": f"{order.order_number}-{attempt}"[:40],
                "payment_capture": 1,
                "notes": {
                    "order_number": order.order_number,
                    "urbancart_order_id": str(order.id),
                },
            }
        )
        if int(remote.get("amount") or 0) != order.total_paise or str(remote.get("currency") or "") != "INR":
            raise _http_error(status.HTTP_502_BAD_GATEWAY, "PAYMENT_AMOUNT_MISMATCH", "Razorpay returned an unexpected order amount.")
        payment.razorpay_order_id = str(remote["id"])
        payment.provider = "razorpay"
        payment.is_test = settings.razorpay_is_test_mode
        payment.status = "created"
        payment.failure_reason = None
        _audit(db, order, action="razorpay_order_created", actor_user_id=user.id, payment_id=payment.id, amount_paise=order.total_paise)

    db.commit()
    return PaymentStartResponse(
        order_number=order.order_number,
        razorpay_order_id=payment.razorpay_order_id or "",
        razorpay_key_id=settings.razorpay_key_id,
        amount_paise=order.total_paise,
        currency="INR",
        name="UrbanCart",
        description=f"Order {order.order_number}",
        prefill_name=user.full_name,
        prefill_email=user.email,
        prefill_contact=order.shipping_phone,
        is_test=settings.razorpay_is_test_mode,
        reservation_expires_at=order.reservation_expires_at,
    )


def _captured_remote_payment(gateway, razorpay_order_id: str, amount_paise: int) -> dict[str, Any] | None:
    for item in gateway.fetch_order_payments(razorpay_order_id):
        if str(item.get("status")) == "captured" and int(item.get("amount") or 0) == amount_paise and str(item.get("currency") or "") == "INR":
            return item
        if str(item.get("status")) == "authorized" and int(item.get("amount") or 0) == amount_paise:
            return item
    return None


def _assert_remote_payment(remote: dict[str, Any], *, stored_order_id: str, amount_paise: int) -> None:
    if str(remote.get("order_id") or "") != stored_order_id:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "PAYMENT_ORDER_MISMATCH", "The payment does not belong to this order.")
    if int(remote.get("amount") or 0) != amount_paise:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "PAYMENT_AMOUNT_MISMATCH", "The payment amount does not match this order.")
    if str(remote.get("currency") or "") != "INR":
        raise _http_error(status.HTTP_400_BAD_REQUEST, "PAYMENT_CURRENCY_MISMATCH", "The payment currency must be INR.")


def _ensure_captured(gateway, remote: dict[str, Any], amount_paise: int) -> dict[str, Any]:
    remote_status = str(remote.get("status") or "")
    if remote_status == "captured" or remote.get("captured") is True:
        return remote
    if remote_status == "authorized":
        captured = gateway.capture_payment(str(remote["id"]), amount_paise, "INR")
        if str(captured.get("status") or "") != "captured" and captured.get("captured") is not True:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "PAYMENT_NOT_CAPTURED", "The payment has not been captured.")
        return captured
    raise _http_error(status.HTTP_400_BAD_REQUEST, "PAYMENT_NOT_CAPTURED", "The payment has not been captured.")


def verify_payment(db: Session, user: User, payload: PaymentVerifyRequest) -> OrderDetail:
    expire_stale_reservations(db, skip_order_number=payload.order_number)
    order = _load_order(db, order_number=payload.order_number, lock=True)
    if order is None or order.user_id != user.id:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    if order.payment_method == "cod":
        raise _http_error(status.HTTP_400_BAD_REQUEST, "COD_NOT_PAYABLE", "Cash on Delivery orders are collected on delivery.")
    require_razorpay_ready()
    if order.payment_status in {"paid", "partially_refunded", "refunded"} and order.status != "pending_payment":
        return serialize_order(order)

    payment = next((item for item in order.payments if item.razorpay_order_id == payload.razorpay_order_id), None)
    if payment is None or not payment.razorpay_order_id:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "PAYMENT_ORDER_MISMATCH", "The Razorpay order does not match this checkout.")

    gateway = get_gateway()
    gateway.verify_payment_signature(payment.razorpay_order_id, payload.razorpay_payment_id, payload.razorpay_signature)
    remote = gateway.fetch_payment(payload.razorpay_payment_id)
    _assert_remote_payment(remote, stored_order_id=payment.razorpay_order_id, amount_paise=order.total_paise)
    captured = _ensure_captured(gateway, remote, order.total_paise)
    _assert_remote_payment(captured, stored_order_id=payment.razorpay_order_id, amount_paise=order.total_paise)
    return apply_captured_payment(
        db,
        order,
        payment=payment,
        remote_payment=captured,
        signature=payload.razorpay_signature,
        user_id=user.id,
    )


def record_payment_failure(db: Session, user: User, payload: PaymentFailureRequest) -> OrderDetail:
    expire_stale_reservations(db)
    order = _load_order(db, order_number=payload.order_number, lock=True)
    if order is None or order.user_id != user.id:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    if order.payment_method == "cod":
        raise _http_error(status.HTTP_400_BAD_REQUEST, "COD_NOT_PAYABLE", "Cash on Delivery orders are collected on delivery.")
    if order.payment_status == "paid":
        return serialize_order(order)
    payment = _latest_open_payment(order)
    if payment is not None and payment.status != "captured":
        payment.status = "failed"
        payment.failure_reason = (payload.reason or "Payment failed.")[:200]
        if payload.razorpay_payment_id:
            payment.razorpay_payment_id = payload.razorpay_payment_id
        _audit(db, order, action="payment_failed", actor_user_id=user.id, payment_id=payment.id, note=payment.failure_reason)
    db.commit()
    loaded = _load_order(db, order_id=order.id)
    assert loaded is not None
    return serialize_order(loaded)


def reconcile_order(db: Session, order: Order) -> bool:
    if not razorpay_ready():
        return False
    payments = [item for item in order.payments if item.razorpay_order_id]
    if not payments:
        return False
    gateway = get_gateway()
    for payment in payments:
        remote = _captured_remote_payment(gateway, payment.razorpay_order_id or "", order.total_paise)
        if remote is None:
            continue
        captured = _ensure_captured(gateway, remote, order.total_paise)
        apply_captured_payment(db, order, payment=payment, remote_payment=captured, signature=None, user_id=None)
        return True
    return False


def reconcile_order_number(db: Session, user: User | None, order_number: str, *, admin: bool = False) -> OrderDetail:
    expire_stale_reservations(db, skip_order_number=order_number)
    order = _load_order(db, order_number=order_number)
    if order is None or (not admin and (user is None or order.user_id != user.id)):
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    changed = False
    if order.payment_status == "pending":
        changed = reconcile_order(db, order) or changed
    if reconcile_pending_refunds(db, order):
        changed = True
    if changed:
        db.commit()
    loaded = _load_order(db, order_number=order_number)
    assert loaded is not None
    return serialize_order(loaded, include_customer=admin)


def reconcile_pending_orders(db: Session) -> dict[str, int]:
    expire_stale_reservations(db)
    pending = db.scalars(select(Order).where(Order.status == "pending_payment", Order.payment_status == "pending")).all()
    recovered = 0
    for order in pending:
        loaded = _load_order(db, order_id=order.id)
        if loaded is not None and reconcile_order(db, loaded):
            recovered += 1
    db.commit()
    return {"checked": len(pending), "recovered": recovered}


def process_webhook(db: Session, *, raw_body: bytes, signature: str | None, event_id: str | None) -> dict[str, str]:
    settings = get_settings()
    if not settings.razorpay_webhook_configured:
        raise _http_error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "WEBHOOK_NOT_CONFIGURED",
            "Razorpay webhook secret is not configured.",
        )
    if not signature:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "WEBHOOK_SIGNATURE_INVALID", "The webhook signature is invalid.")
    body_text = raw_body.decode("utf-8")
    gateway = get_gateway() if razorpay_ready() else None
    if gateway is None:
        require_razorpay_ready()
        gateway = get_gateway()
    gateway.verify_webhook_signature(body_text, signature, settings.razorpay_webhook_secret)

    payload_hash = hashlib.sha256(raw_body).hexdigest()
    resolved_event_id = (event_id or "").strip() or payload_hash
    existing = db.scalar(select(PaymentWebhookEvent).where(PaymentWebhookEvent.event_id == resolved_event_id).with_for_update())
    if existing is not None and existing.status in {"processed", "ignored"}:
        return {"status": "duplicate"}

    try:
        payload = json.loads(body_text)
    except json.JSONDecodeError as exc:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "WEBHOOK_PAYLOAD_INVALID", "The webhook payload is invalid.") from exc

    event_type = str(payload.get("event") or "unknown")
    event_row = existing or PaymentWebhookEvent(
        event_id=resolved_event_id,
        event_type=event_type,
        payload_hash=payload_hash,
        status="received",
        payload=body_text[:20000],
    )
    if existing is None:
        db.add(event_row)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            duplicate = db.scalar(select(PaymentWebhookEvent).where(PaymentWebhookEvent.event_id == resolved_event_id))
            if duplicate is not None and duplicate.status in {"processed", "ignored"}:
                return {"status": "duplicate"}
            raise

    if event_type not in HANDLED_WEBHOOK_EVENTS:
        event_row.status = "ignored"
        event_row.processed_at = _now()
        db.commit()
        return {"status": "ignored"}

    try:
        _apply_webhook_event(db, event_type, payload)
        event_row.status = "processed"
        event_row.processed_at = _now()
        event_row.error_message = None
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        failed = db.scalar(select(PaymentWebhookEvent).where(PaymentWebhookEvent.event_id == resolved_event_id))
        if failed is None:
            failed = PaymentWebhookEvent(
                event_id=resolved_event_id,
                event_type=event_type,
                payload_hash=payload_hash,
                status="failed",
                payload=body_text[:20000],
            )
            db.add(failed)
        failed.status = "failed"
        failed.error_message = str(exc)[:300]
        db.commit()
        raise _http_error(status.HTTP_500_INTERNAL_SERVER_ERROR, "WEBHOOK_PROCESSING_FAILED", "The webhook could not be processed.") from exc
    _notify_webhook_side_effects(db, event_type, payload)
    return {"status": "processed"}


def _notify_webhook_side_effects(db: Session, event_type: str, payload: dict[str, Any]) -> None:
    from app.modules.notifications.service import notify_online_payment, notify_refund
    from app.modules.orders.service import _load_order

    try:
        if event_type in {"payment.authorized", "payment.captured", "order.paid"}:
            payment_entity = _entity(payload, "payment")
            razorpay_order_id = str(payment_entity.get("order_id") or "")
            if not razorpay_order_id and event_type == "order.paid":
                razorpay_order_id = str(_entity(payload, "order").get("id") or "")
            payment = _payment_by_razorpay_order(db, razorpay_order_id) if razorpay_order_id else None
            if payment is None:
                return
            order = _load_order(db, order_id=payment.order_id)
            if order is not None and order.payment_status in {"paid", "partially_refunded", "refunded"}:
                notify_online_payment(db, order)
            return
        if event_type.startswith("refund."):
            refund_entity = _entity(payload, "refund")
            refund_id = str(refund_entity.get("id") or "")
            refund = db.scalar(select(PaymentRefund).where(PaymentRefund.razorpay_refund_id == refund_id)) if refund_id else None
            if refund is None:
                return
            order = _load_order(db, order_id=refund.order_id)
            if order is not None:
                notify_refund(db, order, refund.id, refund.amount_paise, refund.status)
    except Exception:
        return


def _entity(payload: dict[str, Any], name: str) -> dict[str, Any]:
    return dict(((payload.get("payload") or {}).get(name) or {}).get("entity") or {})


def _apply_webhook_event(db: Session, event_type: str, payload: dict[str, Any]) -> None:
    if event_type in {"payment.authorized", "payment.captured", "order.paid"}:
        payment_entity = _entity(payload, "payment")
        if not payment_entity and event_type == "order.paid":
            order_entity = _entity(payload, "order")
            razorpay_order_id = str(order_entity.get("id") or "")
            payment = _payment_by_razorpay_order(db, razorpay_order_id) if razorpay_order_id else None
            if payment is None:
                return
            order = _load_order(db, order_id=payment.order_id, lock=True)
            if order is not None:
                reconcile_order(db, order)
            return
        _handle_payment_success_event(db, payment_entity, require_capture=event_type != "payment.authorized")
        return
    if event_type == "payment.failed":
        _handle_payment_failed_event(db, _entity(payload, "payment"))
        return
    if event_type.startswith("refund."):
        _handle_refund_event(db, event_type, _entity(payload, "refund"), _entity(payload, "payment"))


def _handle_payment_success_event(db: Session, remote: dict[str, Any], *, require_capture: bool) -> None:
    razorpay_order_id = str(remote.get("order_id") or "")
    payment_id = str(remote.get("id") or "")
    if not razorpay_order_id or not payment_id:
        return
    payment = _payment_by_razorpay_order(db, razorpay_order_id)
    if payment is None:
        return
    order = _load_order(db, order_id=payment.order_id, lock=True)
    if order is None:
        return
    if order.payment_status in {"paid", "partially_refunded", "refunded"}:
        return
    gateway = get_gateway()
    fetched = gateway.fetch_payment(payment_id)
    _assert_remote_payment(fetched, stored_order_id=razorpay_order_id, amount_paise=order.total_paise)
    if require_capture or str(fetched.get("status")) == "authorized":
        fetched = _ensure_captured(gateway, fetched, order.total_paise)
    elif str(fetched.get("status")) != "captured":
        return
    apply_captured_payment(db, order, payment=payment, remote_payment=fetched, signature=None, user_id=None, commit=False)


def _handle_payment_failed_event(db: Session, remote: dict[str, Any]) -> None:
    razorpay_order_id = str(remote.get("order_id") or "")
    payment = _payment_by_razorpay_order(db, razorpay_order_id) if razorpay_order_id else None
    if payment is None:
        return
    order = _load_order(db, order_id=payment.order_id, lock=True)
    if order is None or order.payment_status == "paid" or payment.status == "captured":
        return
    payment.status = "failed"
    payment.razorpay_payment_id = str(remote.get("id") or payment.razorpay_payment_id or "") or None
    payment.failure_reason = str(remote.get("error_description") or "Payment failed.")[:200]
    payment.method = str(remote.get("method") or "") or payment.method
    _audit(db, order, action="webhook_payment_failed", payment_id=payment.id, note=payment.failure_reason)


def _pending_refund_amount(payment: Payment) -> int:
    return sum(item.amount_paise for item in payment.refunds if item.status == "pending")


def refundable_amount(payment: Payment) -> int:
    if payment.status != "captured":
        return 0
    return max(payment.amount_paise - payment.amount_refunded_paise - _pending_refund_amount(payment), 0)


def _refund_matches_provider(remote: dict[str, Any], refund: PaymentRefund, payment: Payment) -> bool:
    remote_id = str(remote.get("id") or "")
    if refund.razorpay_refund_id and remote_id and remote_id != refund.razorpay_refund_id:
        return False
    remote_payment_id = str(remote.get("payment_id") or "")
    if payment.razorpay_payment_id and remote_payment_id and remote_payment_id != payment.razorpay_payment_id:
        return False
    remote_amount = remote.get("amount")
    if remote_amount is not None and int(remote_amount) != refund.amount_paise:
        return False
    return True


def _apply_verified_refund(
    db: Session,
    order: Order,
    payment: Payment,
    refund: PaymentRefund,
    remote: dict[str, Any],
    *,
    actor_user_id: UUID | None,
    cancel_order: bool,
) -> None:
    if not _refund_matches_provider(remote, refund, payment):
        return
    remote_id = str(remote.get("id") or "") or None
    if remote_id and not refund.razorpay_refund_id:
        refund.razorpay_refund_id = remote_id
    remote_status = str(remote.get("status") or "")
    if remote_status == "processed":
        _mark_refund_processed(db, order, payment, refund, actor_user_id=actor_user_id, cancel_order=cancel_order)
        return
    if remote_status == "failed" and refund.status != "processed":
        refund.status = "failed"
        refund.failure_reason = "Razorpay could not process the refund."
        _audit(
            db,
            order,
            action="refund_failed",
            actor_user_id=actor_user_id,
            payment_id=payment.id,
            refund_id=refund.id,
            amount_paise=refund.amount_paise,
        )
        return
    if refund.status != "processed":
        refund.status = "pending"


def _verify_refund_with_provider(
    db: Session,
    order: Order,
    payment: Payment,
    refund: PaymentRefund,
    *,
    actor_user_id: UUID | None,
    cancel_order: bool,
    fallback: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    remote = fallback
    if refund.razorpay_refund_id:
        try:
            remote = get_gateway().fetch_refund(refund.razorpay_refund_id)
        except HTTPException:
            remote = None
    if remote is None:
        if refund.status != "processed":
            refund.status = "pending"
        return None
    _apply_verified_refund(
        db,
        order,
        payment,
        refund,
        remote,
        actor_user_id=actor_user_id,
        cancel_order=cancel_order,
    )
    return remote


def reconcile_pending_refunds(db: Session, order: Order) -> bool:
    if not razorpay_ready():
        return False
    refunds = list(
        db.scalars(
            select(PaymentRefund)
            .where(PaymentRefund.order_id == order.id, PaymentRefund.status == "pending")
            .with_for_update()
        ).all()
    )
    if not refunds:
        return False
    changed = False
    for refund in refunds:
        if not refund.razorpay_refund_id:
            continue
        payment = db.scalar(select(Payment).options(selectinload(Payment.refunds)).where(Payment.id == refund.payment_id).with_for_update())
        if payment is None:
            continue
        loaded = _load_order(db, order_id=order.id, lock=True)
        if loaded is None:
            continue
        before = (refund.status, loaded.payment_status)
        verified = _verify_refund_with_provider(
            db,
            loaded,
            payment,
            refund,
            actor_user_id=None,
            cancel_order=False,
        )
        if verified is not None and (refund.status, loaded.payment_status) != before:
            changed = True
        elif verified is not None and refund.status == "pending":
            changed = True
    return changed


def initiate_cancellation_refund(
    db: Session,
    order: Order,
    payment: Payment,
    *,
    actor_user_id: UUID | None,
    reason: str,
    idempotency_key: str | None = None,
) -> PaymentRefund | None:
    if payment.status != "captured" or not payment.razorpay_payment_id or payment.provider != "razorpay":
        return None
    require_razorpay_ready()
    if idempotency_key:
        existing = db.scalar(
            select(PaymentRefund).where(PaymentRefund.order_id == order.id, PaymentRefund.idempotency_key == idempotency_key)
        )
        if existing is not None:
            _verify_refund_with_provider(
                db,
                order,
                payment,
                existing,
                actor_user_id=actor_user_id,
                cancel_order=False,
            )
            if existing.status == "failed":
                raise _http_error(
                    status.HTTP_502_BAD_GATEWAY,
                    "REFUND_FAILED",
                    "The refund could not be started, so the order was not cancelled.",
                )
            return existing
    db.refresh(payment, attribute_names=["refunds"])
    pending = [item for item in payment.refunds if item.status == "pending"]
    available = refundable_amount(payment)
    if available <= 0:
        for item in pending:
            _verify_refund_with_provider(db, order, payment, item, actor_user_id=actor_user_id, cancel_order=False)
            if item.status == "failed":
                raise _http_error(
                    status.HTTP_502_BAD_GATEWAY,
                    "REFUND_FAILED",
                    "The refund could not be started, so the order was not cancelled.",
                )
        return pending[0] if pending else None
    refund = PaymentRefund(
        payment_id=payment.id,
        order_id=order.id,
        amount_paise=available,
        status="pending",
        reason=reason[:200],
        receipt=f"{order.order_number}-cx"[:40],
        idempotency_key=idempotency_key,
        requested_by_user_id=actor_user_id,
    )
    db.add(refund)
    db.flush()
    try:
        remote = get_gateway().refund_payment(
            payment.razorpay_payment_id,
            {
                "amount": available,
                "speed": "normal",
                "receipt": refund.receipt,
                "notes": {"order_number": order.order_number, "reason": reason[:200]},
            },
        )
    except HTTPException as exc:
        refund.status = "failed"
        refund.failure_reason = "Razorpay could not create the refund."
        _audit(
            db,
            order,
            action="cancellation_refund_failed",
            actor_user_id=actor_user_id,
            payment_id=payment.id,
            refund_id=refund.id,
            amount_paise=available,
            note=str(exc.detail)[:300],
        )
        raise _http_error(
            status.HTTP_502_BAD_GATEWAY,
            "REFUND_FAILED",
            "The refund could not be started, so the order was not cancelled.",
        ) from exc
    refund.razorpay_refund_id = str(remote.get("id") or "") or None
    verified = _verify_refund_with_provider(
        db,
        order,
        payment,
        refund,
        actor_user_id=actor_user_id,
        cancel_order=False,
        fallback=None,
    )
    if verified is None and str(remote.get("status") or "") == "failed":
        refund.status = "failed"
        refund.failure_reason = "Razorpay rejected the refund."
    if refund.status == "failed":
        raise _http_error(
            status.HTTP_502_BAD_GATEWAY,
            "REFUND_FAILED",
            "The refund could not be started, so the order was not cancelled.",
        )
    _audit(
        db,
        order,
        action="cancellation_refund_requested",
        actor_user_id=actor_user_id,
        payment_id=payment.id,
        refund_id=refund.id,
        amount_paise=available,
        note=reason[:200],
    )
    return refund


def request_system_refund(db: Session, order: Order, payment: Payment, *, reason: str) -> None:
    if payment.status != "captured" or not payment.razorpay_payment_id or payment.provider != "razorpay":
        _audit(db, order, action="refund_skipped", payment_id=payment.id, note=reason)
        return
    db.refresh(payment, attribute_names=["refunds"])
    available = refundable_amount(payment)
    if available <= 0:
        return
    refund = PaymentRefund(
        payment_id=payment.id,
        order_id=order.id,
        amount_paise=available,
        status="pending",
        reason=reason[:200],
        receipt=f"{order.order_number}-late"[:40],
    )
    db.add(refund)
    db.flush()
    try:
        remote = get_gateway().refund_payment(
            payment.razorpay_payment_id,
            {"amount": available, "speed": "normal", "receipt": refund.receipt, "notes": {"reason": reason[:200]}},
        )
        refund.razorpay_refund_id = str(remote.get("id") or "") or None
        _verify_refund_with_provider(db, order, payment, refund, actor_user_id=None, cancel_order=False)
        _audit(db, order, action="system_refund_requested", payment_id=payment.id, refund_id=refund.id, amount_paise=available, note=reason)
    except HTTPException as exc:
        refund.status = "failed"
        refund.failure_reason = "Automatic refund could not be created."
        _audit(db, order, action="system_refund_failed", payment_id=payment.id, refund_id=refund.id, amount_paise=available, note=str(exc.detail)[:300])


def request_admin_refund(
    db: Session,
    admin: User,
    order_number: str,
    payload: AdminRefundRequest,
    idempotency_key: str | None,
) -> OrderDetail:
    expire_stale_reservations(db)
    require_razorpay_ready()
    order = _load_order(db, order_number=order_number, lock=True)
    if order is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    payment = next((item for item in order.payments if item.status == "captured"), None)
    if payment is None or not payment.razorpay_payment_id:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "REFUND_NOT_AVAILABLE", "This order has no captured Razorpay payment.")
    if payment.provider != "razorpay":
        raise _http_error(status.HTTP_400_BAD_REQUEST, "REFUND_NOT_AVAILABLE", "Development test payments cannot be refunded through Razorpay.")

    if idempotency_key:
        existing = db.scalar(
            select(PaymentRefund).where(PaymentRefund.order_id == order.id, PaymentRefund.idempotency_key == idempotency_key)
        )
        if existing is not None:
            loaded = _load_order(db, order_id=order.id)
            assert loaded is not None
            return serialize_order(loaded, include_customer=True)

    db.refresh(payment, attribute_names=["refunds"])
    available = refundable_amount(payment)
    amount = payload.amount_paise if payload.amount_paise is not None else available
    if amount <= 0 or amount > available:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "REFUND_AMOUNT_INVALID", "The refund amount is not available.")

    refund = PaymentRefund(
        payment_id=payment.id,
        order_id=order.id,
        amount_paise=amount,
        status="pending",
        reason=payload.reason,
        receipt=f"{order.order_number}-rf"[:40],
        idempotency_key=idempotency_key,
        requested_by_user_id=admin.id,
    )
    db.add(refund)
    db.flush()
    gateway = get_gateway()
    remote = gateway.refund_payment(
        payment.razorpay_payment_id,
        {
            "amount": amount,
            "speed": "normal",
            "receipt": refund.receipt,
            "notes": {"order_number": order.order_number, "reason": payload.reason or "Admin refund"},
        },
    )
    refund.razorpay_refund_id = str(remote.get("id") or "") or None
    verified = _verify_refund_with_provider(
        db,
        order,
        payment,
        refund,
        actor_user_id=admin.id,
        cancel_order=payload.cancel_order,
    )
    if verified is None and str(remote.get("status") or "") == "failed":
        refund.status = "failed"
        refund.failure_reason = "Razorpay rejected the refund."
    _audit(
        db,
        order,
        action="admin_refund_requested",
        actor_user_id=admin.id,
        payment_id=payment.id,
        refund_id=refund.id,
        amount_paise=amount,
        note=payload.reason,
    )
    if order.status == "cancelled" and not order.cancellation_reason:
        order.cancellation_reason = "administrator"
        if payload.reason:
            order.cancellation_comments = payload.reason[:300]
    db.commit()
    loaded = _load_order(db, order_id=order.id)
    assert loaded is not None
    from app.modules.notifications.service import notify_refund

    notify_refund(db, loaded, refund.id, refund.amount_paise, refund.status)
    return serialize_order(loaded, include_customer=True)


def _mark_refund_processed(
    db: Session,
    order: Order,
    payment: Payment,
    refund: PaymentRefund,
    *,
    actor_user_id: UUID | None,
    cancel_order: bool,
) -> None:
    if refund.status == "processed":
        return
    refund.status = "processed"
    payment.amount_refunded_paise += refund.amount_paise
    if payment.amount_refunded_paise >= payment.amount_paise:
        order.payment_status = "refunded"
    else:
        order.payment_status = "partially_refunded"
    _audit(
        db,
        order,
        action="refund_processed",
        actor_user_id=actor_user_id,
        payment_id=payment.id,
        refund_id=refund.id,
        amount_paise=refund.amount_paise,
    )
    should_restock = (
        payment.amount_refunded_paise >= payment.amount_paise
        and order.status in {"confirmed", "processing", "pending_payment"}
        and order.fulfillment_status in {"unfulfilled", "processing"}
    )
    if cancel_order or should_restock:
        from app.modules.orders.service import _cancel_order

        if order.status != "cancelled" and order.status in {"pending_payment", "confirmed", "processing"}:
            _cancel_order(
                db,
                order,
                user_id=actor_user_id,
                note="Order cancelled after refund.",
                reason=order.cancellation_reason,
            )
            if payment.amount_refunded_paise >= payment.amount_paise:
                order.payment_status = "refunded"


def _handle_refund_event(db: Session, event_type: str, refund_entity: dict[str, Any], payment_entity: dict[str, Any]) -> None:
    refund_id = str(refund_entity.get("id") or "")
    payment_id = str(refund_entity.get("payment_id") or payment_entity.get("id") or "")
    refund = db.scalar(select(PaymentRefund).where(PaymentRefund.razorpay_refund_id == refund_id).with_for_update()) if refund_id else None
    payment = None
    if refund is not None:
        payment = db.scalar(select(Payment).options(selectinload(Payment.refunds)).where(Payment.id == refund.payment_id).with_for_update())
    elif payment_id:
        payment = db.scalar(select(Payment).options(selectinload(Payment.refunds)).where(Payment.razorpay_payment_id == payment_id).with_for_update())
        if payment is not None and refund_id:
            refund = PaymentRefund(
                payment_id=payment.id,
                order_id=payment.order_id,
                amount_paise=int(refund_entity.get("amount") or 0),
                status="pending",
                razorpay_refund_id=refund_id,
                reason="Razorpay refund",
            )
            db.add(refund)
            db.flush()
    if payment is None or refund is None:
        return
    order = _load_order(db, order_id=payment.order_id, lock=True)
    if order is None:
        return
    if event_type == "refund.failed":
        if refund.status != "processed":
            refund.status = "failed"
            refund.failure_reason = "Razorpay could not process the refund."
            _audit(db, order, action="refund_failed", payment_id=payment.id, refund_id=refund.id, amount_paise=refund.amount_paise)
        return
    if event_type in {"refund.processed", "refund.created"} and str(refund_entity.get("status") or "") == "processed":
        _mark_refund_processed(db, order, payment, refund, actor_user_id=None, cancel_order=False)
    elif event_type == "refund.created":
        refund.status = "pending" if refund.status != "processed" else refund.status


def load_order_payment_extras(db: Session, order: Order) -> tuple[list[PaymentRefund], list[PaymentAuditEvent]]:
    refunds = db.scalars(select(PaymentRefund).where(PaymentRefund.order_id == order.id).order_by(PaymentRefund.created_at)).all()
    audit = db.scalars(select(PaymentAuditEvent).where(PaymentAuditEvent.order_id == order.id).order_by(PaymentAuditEvent.created_at)).all()
    return list(refunds), list(audit)

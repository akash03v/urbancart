from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.common.errors import error_body
from app.modules.catalog.models import ProductVariant
from app.modules.inventory.service import get_store_settings, record_stock_movement
from app.modules.notifications.service import notify_refund, notify_return
from app.modules.orders.models import Order, OrderItem
from app.modules.payments.models import Payment, PaymentRefund
from app.modules.returns.models import ReturnAuditEvent, ReturnItem, ReturnRequest
from app.modules.returns.schemas import (
    ReturnAdminUpdate,
    ReturnAuditPublic,
    ReturnItemPublic,
    ReturnListResponse,
    ReturnRequestPublic,
    ReturnRequestWrite,
)
from app.modules.users.models import User

OPEN_STATUSES = {"requested", "approved", "inspecting"}


def _error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def _now() -> datetime:
    return datetime.now(UTC)


def _load(db: Session, request_id: UUID) -> ReturnRequest | None:
    return db.scalar(
        select(ReturnRequest)
        .options(
            selectinload(ReturnRequest.items).selectinload(ReturnItem.order_item),
            selectinload(ReturnRequest.audit_events),
            selectinload(ReturnRequest.order),
            selectinload(ReturnRequest.user),
        )
        .where(ReturnRequest.id == request_id)
    )


def _serialize(request: ReturnRequest, *, include_customer: bool = False) -> ReturnRequestPublic:
    order = request.order
    return ReturnRequestPublic(
        id=request.id,
        order_number=order.order_number if order else "",
        status=request.status,
        reason=request.reason,
        comments=request.comments,
        admin_note=request.admin_note,
        refund_amount_paise=request.refund_amount_paise,
        payment_method=order.payment_method if order else "razorpay",
        inventory_restored=request.inventory_restored,
        created_at=request.created_at,
        updated_at=request.updated_at,
        items=[
            ReturnItemPublic(
                order_item_id=item.order_item_id,
                product_name=item.order_item.product_name if item.order_item else "",
                variant_label=item.order_item.variant_label if item.order_item else "",
                quantity=item.quantity,
                refund_paise=item.refund_paise,
            )
            for item in request.items
        ],
        audit=[
            ReturnAuditPublic(action=event.action, note=event.note, created_at=event.created_at)
            for event in sorted(request.audit_events, key=lambda item: item.created_at)
        ],
        customer_name=request.user.full_name if include_customer and request.user else None,
        customer_email=request.user.email if include_customer and request.user else None,
    )


def _audit(db: Session, request: ReturnRequest, action: str, actor_id: UUID | None, note: str | None) -> None:
    db.add(ReturnAuditEvent(return_request_id=request.id, actor_user_id=actor_id, action=action, note=note))


def _delivered_at(order: Order) -> datetime | None:
    events = [event.created_at for event in order.events if event.to_status == "delivered"]
    if events:
        value = events[-1]
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    return None


def _refund_for_item(order: Order, item: OrderItem, quantity: int) -> int:
    line = (item.line_total_paise * quantity) // item.quantity
    if order.subtotal_paise <= 0:
        return line
    merchandise = order.subtotal_paise - order.discount_paise
    return (line * merchandise) // order.subtotal_paise


def returned_quantity(db: Session, order_item_id: UUID, *, exclude_request_id: UUID | None = None) -> int:
    query = (
        select(func.coalesce(func.sum(ReturnItem.quantity), 0))
        .join(ReturnRequest, ReturnRequest.id == ReturnItem.return_request_id)
        .where(ReturnItem.order_item_id == order_item_id, ReturnRequest.status != "rejected")
    )
    if exclude_request_id is not None:
        query = query.where(ReturnRequest.id != exclude_request_id)
    return int(db.scalar(query) or 0)


def create_return(db: Session, user: User, payload: ReturnRequestWrite) -> ReturnRequestPublic:
    settings = get_store_settings(db)
    if not settings.returns_enabled:
        raise _error(status.HTTP_400_BAD_REQUEST, "RETURNS_DISABLED", "Returns are currently disabled.")
    if payload.reason == "other" and not payload.comments:
        raise _error(status.HTTP_400_BAD_REQUEST, "RETURN_COMMENTS_REQUIRED", "Add comments when the reason is Other.")
    order = db.scalar(
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.events), selectinload(Order.payments))
        .where(Order.order_number == payload.order_number, Order.user_id == user.id)
        .with_for_update()
    )
    if order is None:
        raise _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    if order.status != "delivered":
        raise _error(status.HTTP_400_BAD_REQUEST, "RETURN_NOT_ELIGIBLE", "Returns are allowed only after delivery.")
    delivered_at = _delivered_at(order)
    if delivered_at is None or delivered_at + timedelta(days=settings.return_window_days) < _now():
        raise _error(status.HTTP_400_BAD_REQUEST, "RETURN_WINDOW_CLOSED", "The return window for this order has closed.")

    items_by_id = {item.id: item for item in order.items}
    request = ReturnRequest(
        order_id=order.id,
        user_id=user.id,
        status="requested",
        reason=payload.reason,
        comments=payload.comments,
        refund_amount_paise=0,
    )
    db.add(request)
    db.flush()
    total = 0
    seen: set[UUID] = set()
    reserved: dict[UUID, int] = {}
    for line in payload.items:
        if line.order_item_id in seen:
            raise _error(status.HTTP_400_BAD_REQUEST, "RETURN_DUPLICATE_ITEM", "Each order item can appear only once in a return.")
        seen.add(line.order_item_id)
        order_item = items_by_id.get(line.order_item_id)
        if order_item is None:
            raise _error(status.HTTP_400_BAD_REQUEST, "RETURN_ITEM_INVALID", "A selected item is not part of this order.")
        already = returned_quantity(db, order_item.id) + reserved.get(order_item.id, 0)
        reserved[order_item.id] = reserved.get(order_item.id, 0) + line.quantity
        if line.quantity + already > order_item.quantity:
            raise _error(status.HTTP_400_BAD_REQUEST, "RETURN_QUANTITY_INVALID", "That quantity has already been returned or requested.")
        refund_paise = _refund_for_item(order, order_item, line.quantity)
        total += refund_paise
        db.add(ReturnItem(return_request_id=request.id, order_item_id=order_item.id, quantity=line.quantity, refund_paise=refund_paise))
    request.refund_amount_paise = total
    _audit(db, request, "requested", user.id, payload.comments)
    db.commit()
    loaded = _load(db, request.id)
    assert loaded is not None
    notify_return(db, loaded, "return_requested")
    loaded = _load(db, request.id)
    assert loaded is not None
    return _serialize(loaded)


def list_customer_returns(db: Session, user: User, *, page: int, page_size: int) -> ReturnListResponse:
    total = db.scalar(select(func.count()).select_from(ReturnRequest).where(ReturnRequest.user_id == user.id)) or 0
    ids = db.scalars(
        select(ReturnRequest.id)
        .where(ReturnRequest.user_id == user.id)
        .order_by(ReturnRequest.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = []
    for item_id in ids:
        loaded = _load(db, item_id)
        if loaded is not None:
            items.append(_serialize(loaded))
    return ReturnListResponse(items=items, page=page, page_size=page_size, total=int(total))


def get_customer_return(db: Session, user: User, request_id: UUID) -> ReturnRequestPublic:
    loaded = _load(db, request_id)
    if loaded is None or loaded.user_id != user.id:
        raise _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Return request not found.")
    return _serialize(loaded)


def list_admin_returns(db: Session, *, page: int, page_size: int, status_filter: str | None) -> ReturnListResponse:
    query = select(ReturnRequest.id).order_by(ReturnRequest.created_at.desc())
    count_query = select(func.count()).select_from(ReturnRequest)
    if status_filter:
        query = query.where(ReturnRequest.status == status_filter)
        count_query = count_query.where(ReturnRequest.status == status_filter)
    total = db.scalar(count_query) or 0
    ids = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    items = []
    for item_id in ids:
        loaded = _load(db, item_id)
        if loaded is not None:
            items.append(_serialize(loaded, include_customer=True))
    return ReturnListResponse(items=items, page=page, page_size=page_size, total=int(total))


def get_admin_return(db: Session, request_id: UUID) -> ReturnRequestPublic:
    loaded = _load(db, request_id)
    if loaded is None:
        raise _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Return request not found.")
    return _serialize(loaded, include_customer=True)


def _restore_inventory(db: Session, request: ReturnRequest) -> None:
    if request.inventory_restored:
        return
    for item in request.items:
        order_item = item.order_item
        if order_item is None or order_item.variant_id is None:
            continue
        variant = db.scalar(select(ProductVariant).where(ProductVariant.id == order_item.variant_id).with_for_update())
        if variant is None:
            continue
        previous = variant.stock_quantity
        variant.stock_quantity = previous + item.quantity
        record_stock_movement(
            db,
            variant,
            quantity_before=previous,
            quantity_after=variant.stock_quantity,
            reason="return",
            admin_user_id=None,
            note=f"Return {request.id}",
        )
    request.inventory_restored = True


def _refund_cod(db: Session, order: Order, request: ReturnRequest, admin: User) -> PaymentRefund | None:
    payment = next((item for item in order.payments if item.provider == "cod"), None)
    if payment is None:
        raise _error(status.HTTP_400_BAD_REQUEST, "REFUND_NOT_AVAILABLE", "This Cash on Delivery payment cannot be refunded.")
    if payment.status != "captured" or order.payment_status not in {"paid", "partially_refunded"}:
        return None
    already_refunded = payment.amount_refunded_paise or 0
    amount = min(request.refund_amount_paise, max(payment.amount_paise - already_refunded, 0))
    if amount <= 0:
        return None
    refund = PaymentRefund(
        payment_id=payment.id,
        order_id=order.id,
        amount_paise=amount,
        status="processed",
        reason=f"COD return {request.id}",
        receipt=f"{order.order_number}-codrt"[:40],
        requested_by_user_id=admin.id,
    )
    db.add(refund)
    db.flush()
    payment.amount_refunded_paise = already_refunded + amount
    if payment.amount_refunded_paise >= payment.amount_paise:
        order.payment_status = "refunded"
    else:
        order.payment_status = "partially_refunded"
    return refund


def _refund_razorpay(db: Session, order: Order, request: ReturnRequest, admin: User) -> PaymentRefund:
    from app.modules.payments.gateway import get_gateway, require_razorpay_ready
    from app.modules.payments.service import _verify_refund_with_provider, refundable_amount

    require_razorpay_ready()
    payment = next((item for item in order.payments if item.status == "captured" and item.provider == "razorpay"), None)
    if payment is None or not payment.razorpay_payment_id:
        raise _error(status.HTTP_400_BAD_REQUEST, "REFUND_NOT_AVAILABLE", "This order has no captured Razorpay payment.")
    db.refresh(payment, attribute_names=["refunds"])
    available = refundable_amount(payment)
    amount = min(request.refund_amount_paise, available)
    if amount <= 0:
        raise _error(status.HTTP_400_BAD_REQUEST, "REFUND_NOT_AVAILABLE", "There is no refundable amount left on this order.")
    refund = PaymentRefund(
        payment_id=payment.id,
        order_id=order.id,
        amount_paise=amount,
        status="pending",
        reason=f"Return {request.id}",
        receipt=f"{order.order_number}-rt"[:40],
        requested_by_user_id=admin.id,
        idempotency_key=f"return-{request.id}",
    )
    db.add(refund)
    db.flush()
    remote = get_gateway().refund_payment(
        payment.razorpay_payment_id,
        {"amount": amount, "speed": "normal", "receipt": refund.receipt, "notes": {"return_id": str(request.id)}},
    )
    refund.razorpay_refund_id = str(remote.get("id") or "") or None
    _verify_refund_with_provider(db, order, payment, refund, actor_user_id=admin.id, cancel_order=False)
    return refund


def update_admin_return(db: Session, admin: User, request_id: UUID, payload: ReturnAdminUpdate) -> ReturnRequestPublic:
    request = db.scalar(select(ReturnRequest).where(ReturnRequest.id == request_id).with_for_update())
    if request is None:
        raise _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Return request not found.")
    loaded = _load(db, request.id)
    assert loaded is not None
    action = payload.action
    if action == "approve":
        if loaded.status != "requested":
            raise _error(status.HTTP_400_BAD_REQUEST, "RETURN_ACTION_INVALID", "Only requested returns can be approved.")
        loaded.status = "approved"
        loaded.admin_note = payload.note
        _audit(db, loaded, "approved", admin.id, payload.note)
        db.commit()
        notify_return(db, loaded, "return_approved")
    elif action == "reject":
        if loaded.status not in {"requested", "approved", "inspecting"}:
            raise _error(status.HTTP_400_BAD_REQUEST, "RETURN_ACTION_INVALID", "This return can no longer be rejected.")
        loaded.status = "rejected"
        loaded.admin_note = payload.note
        _audit(db, loaded, "rejected", admin.id, payload.note)
        db.commit()
        notify_return(db, loaded, "return_rejected")
    elif action == "inspect":
        if loaded.status != "approved":
            raise _error(status.HTTP_400_BAD_REQUEST, "RETURN_ACTION_INVALID", "Approve the return before inspection.")
        loaded.status = "inspecting"
        loaded.admin_note = payload.note
        _audit(db, loaded, "inspecting", admin.id, payload.note)
        db.commit()
    elif action == "complete":
        if loaded.status == "completed":
            return _serialize(loaded, include_customer=True)
        if loaded.status != "inspecting":
            raise _error(status.HTTP_400_BAD_REQUEST, "RETURN_ACTION_INVALID", "Inspect the return before completing it.")
        order = db.scalar(
            select(Order).options(selectinload(Order.payments), selectinload(Order.items)).where(Order.id == loaded.order_id).with_for_update()
        )
        assert order is not None
        refund = None
        if loaded.refund_id is None and loaded.refund_amount_paise > 0:
            if order.payment_method == "cod":
                refund = _refund_cod(db, order, loaded, admin)
            else:
                refund = _refund_razorpay(db, order, loaded, admin)
            if refund is not None:
                loaded.refund_id = refund.id
                db.flush()
                db.refresh(refund)
                if refund.status != "processed":
                    db.commit()
                    raise _error(
                        status.HTTP_400_BAD_REQUEST,
                        "RETURN_REFUND_PENDING",
                        "The refund is not verified yet. Complete the return after the refund is processed.",
                    )
        _restore_inventory(db, loaded)
        loaded.status = "completed"
        loaded.admin_note = payload.note
        _audit(db, loaded, "completed", admin.id, payload.note)
        db.commit()
        if refund is not None:
            notify_refund(db, order, refund.id, refund.amount_paise, refund.status)
        notify_return(db, loaded, "return_completed")
    refreshed = _load(db, request_id)
    assert refreshed is not None
    return _serialize(refreshed, include_customer=True)


def order_return_eligibility(db: Session, order: Order) -> dict:
    settings = get_store_settings(db)
    delivered_at = _delivered_at(order)
    window_open = bool(
        settings.returns_enabled
        and order.status == "delivered"
        and delivered_at is not None
        and delivered_at + timedelta(days=settings.return_window_days) >= _now()
    )
    remaining = []
    for item in order.items:
        left = item.quantity - returned_quantity(db, item.id)
        remaining.append({"order_item_id": str(item.id), "returnable_quantity": max(left, 0)})
    return {
        "returns_enabled": settings.returns_enabled,
        "return_window_days": settings.return_window_days,
        "can_request_return": window_open and any(item["returnable_quantity"] > 0 for item in remaining),
        "items": remaining,
    }

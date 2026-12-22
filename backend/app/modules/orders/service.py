from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, object_session, selectinload

from app.common.errors import error_body
from app.core.config import get_settings
from app.modules.addresses.models import Address
from app.modules.addresses.service import serialize_address
from app.modules.cart.identity import ShopOwner, get_user_cart
from app.modules.cart.models import CartItem
from app.modules.cart.service import get_cart
from app.modules.catalog.models import Product, ProductVariant
from app.modules.catalog.service import _primary_image_url
from app.modules.coupons.models import Coupon, CouponRedemption
from app.modules.coupons.service import calculate_discount_paise, evaluate_coupon
from app.modules.inventory.availability import available_quantity
from app.modules.inventory.service import calculate_shipping_paise, get_store_settings, record_stock_movement
from app.modules.orders.models import InventoryReservation, Order, OrderItem, OrderStatusEvent
from app.modules.orders.schemas import (
    AdminFulfillmentUpdate,
    AdminOrderListItem,
    AdminOrderListResponse,
    CancelOrderRequest,
    CodCollectionRequest,
    CheckoutPreview,
    CheckoutPreviewItem,
    CheckoutRequest,
    OrderDetail,
    OrderEventPublic,
    OrderItemPublic,
    OrderListResponse,
    OrderSummary,
    PaymentAuditPublic,
    PaymentPublic,
    RefundPublic,
    ShippingAddressSnapshot,
    StoreSettingsPublic,
    StoreSettingsUpdate,
)
from app.modules.payments.gateway import razorpay_ready
from app.modules.payments.models import Payment, PaymentAuditEvent, PaymentRefund
from app.modules.users.models import User

CUSTOMER_CANCEL_STATUSES = {"pending_payment", "confirmed", "processing"}
ADMIN_TRANSITIONS = {
    "confirmed": {"processing", "cancelled"},
    "processing": {"shipped", "cancelled"},
    "shipped": {"delivered"},
    "pending_payment": {"cancelled"},
}
FULFILLMENT_TO_ORDER = {
    "processing": "processing",
    "shipped": "shipped",
    "delivered": "delivered",
    "cancelled": "cancelled",
}


def _http_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def next_order_number(db: Session) -> str:
    sequence = db.scalar(text("SELECT nextval('order_number_seq')"))
    return f"UC-{_now().year}-{int(sequence):06d}"


def _variant_label(variant: ProductVariant) -> str:
    parts = [part for part in (variant.color, variant.size) if part]
    return " / ".join(parts) if parts else variant.sku


def _load_order(db: Session, *, order_number: str | None = None, order_id: UUID | None = None, lock: bool = False) -> Order | None:
    query = select(Order).options(
        selectinload(Order.items),
        selectinload(Order.events),
        selectinload(Order.payments).selectinload(Payment.refunds),
        selectinload(Order.reservations),
        selectinload(Order.user),
    )
    if order_number:
        query = query.where(Order.order_number == order_number)
    if order_id:
        query = query.where(Order.id == order_id)
    if lock:
        query = query.with_for_update()
    return db.scalar(query)


def _add_event(db: Session, order: Order, to_status: str, *, from_status: str | None, user_id: UUID | None, note: str | None) -> None:
    db.add(
        OrderStatusEvent(
            order_id=order.id,
            from_status=from_status,
            to_status=to_status,
            note=note,
            changed_by_user_id=user_id,
        )
    )


def _serialized_payment_is_test(payment: Payment) -> bool:
    if payment.is_test:
        return True
    settings = get_settings()
    test_mode = bool(getattr(settings, "razorpay_is_test_mode", True))
    return payment.status != "captured" and test_mode and payment.provider == "razorpay"


def _payment_for(order: Order) -> Payment:
    captured = next((item for item in order.payments if item.status == "captured"), None)
    if captured is not None:
        return captured
    if order.payments:
        return sorted(order.payments, key=lambda item: item.created_at)[-1]
    raise _http_error(status.HTTP_500_INTERNAL_SERVER_ERROR, "PAYMENT_MISSING", "Payment record is missing.")


def _refundable_amount(payment: Payment, refunds: list[PaymentRefund] | None = None) -> int:
    if payment.status != "captured":
        return 0
    pending = 0
    rows = refunds if refunds is not None else (getattr(payment, "refunds", None) or [])
    for item in rows:
        if item.status == "pending":
            pending += item.amount_paise
    refunded = getattr(payment, "amount_refunded_paise", 0) or 0
    return max(payment.amount_paise - refunded - pending, 0)


def refund_display_status(refund: PaymentRefund) -> str:
    if refund.status == "processed":
        return "refunded"
    if refund.status == "failed":
        return "failed"
    if refund.razorpay_refund_id:
        return "processing"
    return "initiated"


def _order_refund_status(payment: Payment, refunds: list[PaymentRefund]) -> str:
    if not refunds:
        return "none"
    display = [refund_display_status(item) for item in refunds]
    pending = any(item in {"initiated", "processing"} for item in display)
    processed_amount = sum(item.amount_paise for item in refunds if item.status == "processed")
    if pending:
        return "processing" if any(item == "processing" for item in display) else "initiated"
    if processed_amount >= payment.amount_paise and payment.amount_paise > 0:
        return "refunded"
    if any(item == "failed" for item in display) and processed_amount < payment.amount_paise:
        return "failed"
    if processed_amount > 0:
        return "processing"
    return "none"


def serialize_order(order: Order, *, include_customer: bool = False) -> OrderDetail:
    payment = _payment_for(order)
    settings = get_settings()
    session = object_session(order)
    refunds: list[PaymentRefund] = []
    audit: list[PaymentAuditEvent] = []
    if session is not None:
        refunds = list(
            session.scalars(select(PaymentRefund).where(PaymentRefund.order_id == order.id).order_by(PaymentRefund.created_at)).all()
        )
        if include_customer:
            audit = list(
                session.scalars(
                    select(PaymentAuditEvent).where(PaymentAuditEvent.order_id == order.id).order_by(PaymentAuditEvent.created_at)
                ).all()
            )
    can_pay = order.status == "pending_payment" and order.payment_status in {"pending", "failed"}
    captured = next((item for item in order.payments if item.status == "captured"), None)
    available = _refundable_amount(captured, refunds) if captured is not None else 0
    cancel_refund_required = (
        order.status in CUSTOMER_CANCEL_STATUSES
        and captured is not None
        and captured.provider == "razorpay"
        and bool(captured.razorpay_payment_id)
        and available > 0
    )
    return OrderDetail(
        id=order.id,
        order_number=order.order_number,
        status=order.status,
        payment_status=order.payment_status,
        fulfillment_status=order.fulfillment_status,
        subtotal_paise=order.subtotal_paise,
        discount_paise=order.discount_paise,
        shipping_paise=order.shipping_paise,
        total_paise=order.total_paise,
        coupon_code=order.coupon_code,
        notes=order.notes,
        courier_name=order.courier_name,
        tracking_number=order.tracking_number,
        is_test=order.is_test,
        payment_method=order.payment_method,
        payment_due_on_delivery=order.payment_method == "cod" and order.payment_status == "pending" and order.status != "cancelled",
        can_collect_cod=(
            include_customer
            and order.payment_method == "cod"
            and order.status == "delivered"
            and order.payment_status == "pending"
        ),
        can_cancel=order.status in CUSTOMER_CANCEL_STATUSES,
        reservation_expires_at=order.reservation_expires_at,
        placed_at=order.placed_at,
        cancelled_at=order.cancelled_at,
        cancellation_reason=order.cancellation_reason,
        cancellation_comments=order.cancellation_comments,
        cancel_refund_required=cancel_refund_required,
        cancel_refund_amount_paise=available if cancel_refund_required else 0,
        refund_status=_order_refund_status(payment, refunds),
        created_at=order.created_at,
        shipping_address=ShippingAddressSnapshot(
            recipient_name=order.shipping_recipient_name,
            phone=order.shipping_phone,
            line1=order.shipping_line1,
            line2=order.shipping_line2,
            landmark=order.shipping_landmark,
            city=order.shipping_city,
            state=order.shipping_state,
            postal_code=order.shipping_postal_code,
            country=order.shipping_country,
        ),
        items=[
            OrderItemPublic(
                id=item.id,
                product_id=item.product_id,
                variant_id=item.variant_id,
                product_name=item.product_name,
                product_slug=item.product_slug,
                variant_label=item.variant_label,
                size=item.size,
                sku=item.sku,
                image_url=item.image_url,
                unit_price_paise=item.unit_price_paise,
                quantity=item.quantity,
                line_total_paise=item.line_total_paise,
            )
            for item in order.items
        ],
        events=[
            OrderEventPublic(
                id=event.id,
                from_status=event.from_status,
                to_status=event.to_status,
                note=event.note,
                created_at=event.created_at,
            )
            for event in order.events
        ],
        payment=PaymentPublic(
            provider=payment.provider,
            status=payment.status,
            amount_paise=payment.amount_paise,
            amount_refunded_paise=getattr(payment, "amount_refunded_paise", 0) or 0,
            currency=payment.currency,
            is_test=_serialized_payment_is_test(payment),
            method=getattr(payment, "method", None),
            razorpay_order_id=payment.razorpay_order_id,
            razorpay_payment_id=payment.razorpay_payment_id,
            razorpay_key_id=getattr(settings, "razorpay_key_id", None) if razorpay_ready() else None,
            failure_reason=payment.failure_reason,
            captured_at=payment.captured_at,
        ),
        refunds=[
            RefundPublic(
                id=item.id,
                amount_paise=item.amount_paise,
                status=item.status,
                razorpay_refund_id=item.razorpay_refund_id,
                reason=item.reason,
                display_status=refund_display_status(item),
                created_at=item.created_at,
            )
            for item in refunds
        ],
        payment_audit=[
            PaymentAuditPublic(
                id=item.id,
                action=item.action,
                amount_paise=item.amount_paise,
                note=item.note,
                created_at=item.created_at,
            )
            for item in audit
        ],
        customer_name=order.user.full_name if include_customer and order.user else None,
        customer_email=order.user.email if include_customer and order.user else None,
        dev_payment_available=(not settings.is_production) and order.status == "pending_payment" and order.payment_method != "cod",
        razorpay_ready=razorpay_ready(),
        can_pay=can_pay and razorpay_ready(),
        can_retry_payment=can_pay and razorpay_ready(),
        refundable_amount_paise=(
            _refundable_amount(payment)
            if include_customer and payment.provider == "razorpay"
            else 0
        ),
        review_eligibility=_review_eligibility(order),
        return_eligibility=_return_eligibility(order),
        can_download_receipt=order.status != "pending_payment",
    )


def _review_eligibility(order: Order) -> list[dict]:
    session = object_session(order)
    if session is None or order.user_id is None:
        return []
    from app.modules.reviews.service import eligibility_for_order

    user = order.user
    if user is None:
        return []
    return [item.model_dump(mode="json") for item in eligibility_for_order(session, user, order)]


def _return_eligibility(order: Order) -> dict | None:
    session = object_session(order)
    if session is None:
        return None
    from app.modules.returns.service import order_return_eligibility

    return order_return_eligibility(session, order)


def expire_stale_reservations(db: Session, *, skip_order_number: str | None = None) -> None:
    now = _now()
    stale = db.scalars(
        select(Order)
        .options(selectinload(Order.payments), selectinload(Order.reservations), selectinload(Order.items))
        .where(
            Order.status == "pending_payment",
            Order.reservation_expires_at.is_not(None),
            Order.reservation_expires_at <= now,
        )
        .with_for_update()
    ).all()
    from app.modules.payments.service import reconcile_order

    changed = False
    for order in stale:
        if skip_order_number and order.order_number == skip_order_number:
            continue
        if reconcile_order(db, order):
            changed = True
            continue
        _cancel_order(
            db,
            order,
            user_id=None,
            note="Payment reservation expired.",
            expired=True,
            reason="reservation_expired",
        )
        changed = True
    if changed:
        db.flush()


def _lock_variants(db: Session, variant_ids: list[UUID]) -> dict[UUID, ProductVariant]:
    if not variant_ids:
        return {}
    rows = db.scalars(
        select(ProductVariant)
        .options(selectinload(ProductVariant.product).selectinload(Product.images))
        .where(ProductVariant.id.in_(sorted(variant_ids, key=str)))
        .order_by(ProductVariant.id)
        .with_for_update()
    ).all()
    return {row.id: row for row in rows}


def _release_reservations(db: Session, order: Order, *, restore_stock: bool) -> None:
    reservations = [item for item in order.reservations if item.status in {"active", "consumed"}]
    variant_ids = [item.variant_id for item in reservations]
    variants = _lock_variants(db, variant_ids)
    for reservation in reservations:
        variant = variants.get(reservation.variant_id)
        if variant is None:
            reservation.status = "released"
            continue
        if reservation.status == "active":
            variant.reserved_quantity = max(variant.reserved_quantity - reservation.quantity, 0)
            reservation.status = "released"
        elif reservation.status == "consumed" and restore_stock:
            previous = variant.stock_quantity
            variant.stock_quantity = previous + reservation.quantity
            record_stock_movement(
                db,
                variant,
                quantity_before=previous,
                quantity_after=variant.stock_quantity,
                reason="cancellation",
                admin_user_id=None,
                note=f"Cancelled order {order.order_number}",
            )
            reservation.status = "released"


def _release_coupon(db: Session, order: Order) -> None:
    redemption = db.scalar(select(CouponRedemption).where(CouponRedemption.order_id == order.id).with_for_update())
    if redemption is None or redemption.status == "released":
        return
    if redemption.status == "redeemed" and order.coupon_id is not None:
        coupon = db.scalar(select(Coupon).where(Coupon.id == order.coupon_id).with_for_update())
        if coupon is not None and coupon.times_used > 0:
            coupon.times_used -= 1
    redemption.status = "released"


def _cancel_order(
    db: Session,
    order: Order,
    *,
    user_id: UUID | None,
    note: str,
    expired: bool = False,
    reason: str | None = None,
    comments: str | None = None,
) -> None:
    if order.status == "cancelled":
        if reason and not order.cancellation_reason:
            order.cancellation_reason = reason
        if comments and not order.cancellation_comments:
            order.cancellation_comments = comments
        return
    if order.status not in CUSTOMER_CANCEL_STATUSES and not expired:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "ORDER_NOT_CANCELLABLE", "This order can no longer be cancelled.")
    previous = order.status
    restore_stock = any(item.status == "consumed" for item in order.reservations) or order.payment_status in {
        "paid",
        "partially_refunded",
        "refunded",
    }
    _release_reservations(db, order, restore_stock=restore_stock)
    _release_coupon(db, order)
    order.status = "cancelled"
    order.fulfillment_status = "cancelled"
    if order.payment_status == "pending":
        order.payment_status = "failed"
        for payment in order.payments:
            if payment.status == "created":
                payment.status = "failed"
                payment.failure_reason = "Reservation expired." if expired else "Order cancelled before payment."
    order.cancelled_at = _now()
    order.reservation_expires_at = None
    if reason:
        order.cancellation_reason = reason
    if comments:
        order.cancellation_comments = comments
    _add_event(db, order, "cancelled", from_status=previous, user_id=user_id, note=note)


def preview_checkout(db: Session, user: User) -> CheckoutPreview:
    expire_stale_reservations(db)
    db.commit()
    owner = ShopOwner(user=user, guest_token=None, guest_token_hash=None)
    cart = get_cart(db, owner)
    settings_row = get_store_settings(db)
    addresses = [
        serialize_address(item).model_dump(mode="json")
        for item in db.scalars(
            select(Address).where(Address.user_id == user.id).order_by(Address.is_default.desc(), Address.created_at.desc())
        ).all()
    ]
    issues: list[str] = []
    if not cart.items:
        issues.append("Your bag is empty.")
    for item in cart.items:
        if not item.available:
            issues.append(f"{item.product_name} ({item.variant_label}) is no longer available in the requested quantity.")
    merchandise = max(cart.subtotal_paise - cart.discount_paise, 0)
    shipping = calculate_shipping_paise(db, merchandise) if cart.items and not issues else 0
    if cart.coupon_error:
        issues.append(cart.coupon_error)
    return CheckoutPreview(
        items=[
            CheckoutPreviewItem(
                variant_id=item.variant_id,
                product_name=item.product_name,
                product_slug=item.product_slug,
                variant_label=item.variant_label,
                size=item.size,
                sku=item.sku,
                image_url=item.image_url,
                unit_price_paise=item.unit_price_paise,
                quantity=item.quantity,
                line_total_paise=item.line_total_paise,
                available=item.available,
                stock_quantity=item.stock_quantity,
            )
            for item in cart.items
        ],
        item_count=cart.item_count,
        subtotal_paise=cart.subtotal_paise,
        discount_paise=cart.discount_paise,
        shipping_paise=shipping,
        total_paise=merchandise + shipping if cart.items and not cart.coupon_error else cart.total_paise,
        coupon_code=cart.coupon.code if cart.coupon and not cart.coupon_error else None,
        coupon_error=cart.coupon_error,
        shipping_fee_paise=settings_row.shipping_fee_paise,
        free_shipping_threshold_paise=settings_row.free_shipping_threshold_paise,
        reservation_minutes=settings_row.reservation_minutes,
        addresses=addresses,
        payment_ready=razorpay_ready(),
        razorpay_ready=razorpay_ready(),
        dev_payment_available=not get_settings().is_production,
        issues=issues,
    )


def place_order(db: Session, user: User, payload: CheckoutRequest, idempotency_key: str | None) -> OrderDetail:
    expire_stale_reservations(db)
    if idempotency_key:
        existing = db.scalar(
            select(Order).where(Order.user_id == user.id, Order.idempotency_key == idempotency_key)
        )
        if existing is not None:
            loaded = _load_order(db, order_id=existing.id)
            assert loaded is not None
            return serialize_order(loaded)

    address = db.scalar(select(Address).where(Address.id == payload.address_id, Address.user_id == user.id))
    if address is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Address not found.")

    cart = get_user_cart(db, user.id)
    if cart is None:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "CART_EMPTY", "Add items to your bag before checkout.")
    cart_items = db.scalars(select(CartItem).where(CartItem.cart_id == cart.id).with_for_update()).all()
    if not cart_items:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "CART_EMPTY", "Add items to your bag before checkout.")

    variants = _lock_variants(db, [item.variant_id for item in cart_items])
    lines: list[tuple[CartItem, ProductVariant, Product]] = []
    subtotal = 0
    for item in cart_items:
        variant = variants.get(item.variant_id)
        if variant is None:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "VARIANT_UNAVAILABLE", "A bag item is no longer available.")
        product = variant.product
        if product.status != "active" or not variant.is_active:
            raise _http_error(
                status.HTTP_400_BAD_REQUEST,
                "VARIANT_UNAVAILABLE",
                f"{product.name} is no longer available.",
            )
        if available_quantity(variant) < item.quantity:
            raise _http_error(
                status.HTTP_400_BAD_REQUEST,
                "INSUFFICIENT_STOCK",
                f"Only {available_quantity(variant)} left for {product.name} ({variant.sku}).",
            )
        lines.append((item, variant, product))
        subtotal += variant.price_paise * item.quantity

    coupon = None
    discount = 0
    coupon_code = payload.coupon_code or cart.coupon_code
    if coupon_code:
        coupon = evaluate_coupon(db, coupon_code, subtotal, user_id=user.id, lock=True)
        discount = calculate_discount_paise(coupon, subtotal)

    merchandise = subtotal - discount
    shipping = calculate_shipping_paise(db, merchandise)
    total = merchandise + shipping
    if payload.expected_total_paise is not None and payload.expected_total_paise != total:
        raise _http_error(
            status.HTTP_409_CONFLICT,
            "PRICE_CHANGED",
            "Prices, stock or shipping changed. Review the updated checkout total.",
        )

    settings_row = get_store_settings(db)
    expires_at = _now() + timedelta(minutes=settings_row.reservation_minutes)
    order = Order(
        order_number=next_order_number(db),
        user_id=user.id,
        status="pending_payment",
        payment_status="pending",
        fulfillment_status="unfulfilled",
        subtotal_paise=subtotal,
        discount_paise=discount,
        shipping_paise=shipping,
        total_paise=total,
        coupon_id=coupon.id if coupon else None,
        coupon_code=coupon.code if coupon else None,
        shipping_recipient_name=address.recipient_name,
        shipping_phone=address.phone,
        shipping_line1=address.line1,
        shipping_line2=address.line2,
        shipping_landmark=address.landmark,
        shipping_city=address.city,
        shipping_state=address.state,
        shipping_postal_code=address.postal_code,
        shipping_country=address.country,
        notes=payload.notes,
        is_test=False,
        payment_method=payload.payment_method,
        idempotency_key=idempotency_key or str(uuid4()),
        reservation_expires_at=None if payload.payment_method == "cod" else expires_at,
    )
    db.add(order)
    db.flush()

    for item, variant, product in lines:
        db.add(
            OrderItem(
                order_id=order.id,
                variant_id=variant.id,
                product_id=product.id,
                product_name=product.name,
                product_slug=product.slug,
                variant_label=_variant_label(variant),
                size=variant.size,
                sku=variant.sku,
                image_url=_primary_image_url(product),
                unit_price_paise=variant.price_paise,
                quantity=item.quantity,
                line_total_paise=variant.price_paise * item.quantity,
            )
        )
        variant.reserved_quantity += item.quantity
        db.add(
            InventoryReservation(
                order_id=order.id,
                variant_id=variant.id,
                quantity=item.quantity,
                status="active",
                expires_at=expires_at,
            )
        )

    db.add(
        Payment(
            order_id=order.id,
            provider="cod" if payload.payment_method == "cod" else "razorpay",
            status="created",
            amount_paise=total,
            currency="INR",
            method="cod" if payload.payment_method == "cod" else None,
            is_test=False if payload.payment_method == "cod" else bool(getattr(get_settings(), "razorpay_is_test_mode", True)),
        )
    )
    if coupon is not None:
        db.add(
            CouponRedemption(
                coupon_id=coupon.id,
                user_id=user.id,
                order_id=order.id,
                discount_paise=discount,
                status="reserved",
            )
        )

    for item in cart_items:
        db.delete(item)
    cart.coupon_code = None
    if payload.payment_method == "cod":
        db.flush()
        loaded_cod = _load_order(db, order_id=order.id, lock=True)
        assert loaded_cod is not None
        _consume_inventory_and_coupon(db, loaded_cod, note=f"COD order {loaded_cod.order_number}")
        loaded_cod.status = "confirmed"
        loaded_cod.payment_status = "pending"
        loaded_cod.fulfillment_status = "unfulfilled"
        loaded_cod.placed_at = _now()
        loaded_cod.reservation_expires_at = None
        _add_event(
            db,
            loaded_cod,
            "confirmed",
            from_status=None,
            user_id=user.id,
            note="Cash on Delivery order confirmed. Payment due on delivery.",
        )
    else:
        _add_event(db, order, "pending_payment", from_status=None, user_id=user.id, note="Order created and inventory reserved.")

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if idempotency_key:
            existing = db.scalar(select(Order).where(Order.user_id == user.id, Order.idempotency_key == idempotency_key))
            if existing is not None:
                loaded = _load_order(db, order_id=existing.id)
                assert loaded is not None
                return serialize_order(loaded)
        raise _http_error(status.HTTP_409_CONFLICT, "CHECKOUT_CONFLICT", "Checkout could not be completed. Try again.") from exc

    loaded = _load_order(db, order_id=order.id)
    assert loaded is not None
    from app.modules.notifications.service import notify_order_confirmation

    notify_order_confirmation(db, loaded)
    return serialize_order(loaded)


def _consume_inventory_and_coupon(db: Session, order: Order, *, note: str) -> None:
    reservations = [item for item in order.reservations if item.status == "active"]
    if not reservations and any(item.status == "consumed" for item in order.reservations):
        return
    variants = _lock_variants(db, [item.variant_id for item in reservations])
    for reservation in reservations:
        variant = variants.get(reservation.variant_id)
        if variant is None or variant.reserved_quantity < reservation.quantity or variant.stock_quantity < reservation.quantity:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "INSUFFICIENT_STOCK", "Stock is no longer available for this order.")
        previous = variant.stock_quantity
        variant.stock_quantity = previous - reservation.quantity
        variant.reserved_quantity = max(variant.reserved_quantity - reservation.quantity, 0)
        reservation.status = "consumed"
        record_stock_movement(
            db,
            variant,
            quantity_before=previous,
            quantity_after=variant.stock_quantity,
            reason="sale",
            admin_user_id=None,
            note=note,
        )

    if order.coupon_id is not None:
        coupon = db.scalar(select(Coupon).where(Coupon.id == order.coupon_id).with_for_update())
        redemption = db.scalar(select(CouponRedemption).where(CouponRedemption.order_id == order.id).with_for_update())
        if coupon is not None and redemption is not None and redemption.status == "reserved":
            if coupon.usage_limit is not None and coupon.times_used >= coupon.usage_limit:
                raise _http_error(status.HTTP_400_BAD_REQUEST, "COUPON_USAGE_LIMIT", "This coupon has reached its usage limit.")
            coupon.times_used += 1
            redemption.status = "redeemed"


def confirm_payment(db: Session, order: Order, *, provider: str, is_test: bool, user_id: UUID | None) -> OrderDetail:
    expire_stale_reservations(db)
    locked = _load_order(db, order_id=order.id, lock=True)
    if locked is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    if locked.payment_method == "cod":
        raise _http_error(status.HTTP_400_BAD_REQUEST, "COD_NOT_PAYABLE", "Cash on Delivery orders are collected on delivery.")
    if locked.payment_status == "paid" and locked.status != "cancelled":
        return serialize_order(locked)
    if locked.status != "pending_payment" or locked.payment_status != "pending":
        raise _http_error(status.HTTP_400_BAD_REQUEST, "PAYMENT_NOT_PENDING", "This order is not awaiting payment.")
    expires = _aware(locked.reservation_expires_at)
    if expires is not None and expires <= _now():
        _cancel_order(
            db,
            locked,
            user_id=None,
            note="Payment reservation expired.",
            expired=True,
            reason="reservation_expired",
        )
        db.commit()
        raise _http_error(status.HTTP_400_BAD_REQUEST, "RESERVATION_EXPIRED", "The payment window for this order expired.")

    _consume_inventory_and_coupon(db, locked, note=f"Paid order {locked.order_number}")

    payment = _payment_for(locked)
    payment.status = "captured"
    payment.provider = provider
    payment.is_test = is_test
    payment.captured_at = _now()
    locked.payment_status = "paid"
    locked.status = "confirmed"
    locked.fulfillment_status = "unfulfilled"
    locked.is_test = is_test or locked.is_test
    locked.placed_at = _now()
    locked.reservation_expires_at = None
    _add_event(
        db,
        locked,
        "confirmed",
        from_status="pending_payment",
        user_id=user_id,
        note="Development test payment captured." if is_test else "Payment captured.",
    )
    db.commit()
    loaded = _load_order(db, order_id=locked.id)
    assert loaded is not None
    from app.modules.notifications.service import notify_online_payment

    notify_online_payment(db, loaded)
    return serialize_order(loaded)


def _rereserve_for_late_payment(db: Session, order: Order) -> bool:
    variant_ids = [item.variant_id for item in order.items if item.variant_id is not None]
    variants = _lock_variants(db, variant_ids)
    needed: dict[UUID, int] = {}
    for item in order.items:
        if item.variant_id is None:
            return False
        needed[item.variant_id] = needed.get(item.variant_id, 0) + item.quantity
    for variant_id, quantity in needed.items():
        variant = variants.get(variant_id)
        if variant is None or available_quantity(variant) < quantity or variant.stock_quantity < quantity:
            return False
    expires_at = _now() + timedelta(minutes=get_store_settings(db).reservation_minutes)
    for variant_id, quantity in needed.items():
        variant = variants[variant_id]
        variant.reserved_quantity += quantity
        db.add(
            InventoryReservation(
                order_id=order.id,
                variant_id=variant_id,
                quantity=quantity,
                status="active",
                expires_at=expires_at,
            )
        )
    if order.coupon_id is not None:
        redemption = db.scalar(select(CouponRedemption).where(CouponRedemption.order_id == order.id).with_for_update())
        if redemption is not None and redemption.status == "released":
            redemption.status = "reserved"
    previous = order.status
    order.status = "pending_payment"
    order.payment_status = "pending"
    order.fulfillment_status = "unfulfilled"
    order.cancelled_at = None
    order.cancellation_reason = None
    order.cancellation_comments = None
    order.reservation_expires_at = expires_at
    _add_event(
        db,
        order,
        "pending_payment",
        from_status=previous,
        user_id=None,
        note="Late payment received. Inventory was reserved again.",
    )
    db.flush()
    refreshed = _load_order(db, order_id=order.id, lock=True)
    if refreshed is not None:
        order.reservations = refreshed.reservations
        order.items = refreshed.items
        order.payments = refreshed.payments
    return True


def _record_unfulfillable_capture(
    db: Session,
    order: Order,
    payment: Payment,
    *,
    remote_payment: dict,
    signature: str | None,
) -> OrderDetail:
    payment.status = "captured"
    payment.provider = "razorpay"
    payment.razorpay_payment_id = str(remote_payment.get("id") or payment.razorpay_payment_id or "") or None
    payment.razorpay_signature = signature
    payment.method = str(remote_payment.get("method") or "") or payment.method
    payment.is_test = get_settings().razorpay_is_test_mode
    payment.captured_at = _now()
    payment.failure_reason = None
    order.is_test = payment.is_test or order.is_test
    if order.status != "cancelled":
        _cancel_order(
            db,
            order,
            user_id=None,
            note="Payment captured after the reservation ended and stock was unavailable.",
            expired=True,
            reason="reservation_expired",
        )
    order.payment_status = "paid"
    _add_event(
        db,
        order,
        order.status,
        from_status=order.status,
        user_id=None,
        note="Captured payment could not be fulfilled. A refund will be issued.",
    )
    db.flush()
    from app.modules.payments.service import request_system_refund

    request_system_refund(db, order, payment, reason="Late payment could not be fulfilled without overselling.")
    db.commit()
    loaded = _load_order(db, order_id=order.id)
    assert loaded is not None
    from app.modules.notifications.service import notify_cancellation, notify_online_payment, notify_refund

    notify_online_payment(db, loaded)
    notify_cancellation(db, loaded)
    refunds = list(db.scalars(select(PaymentRefund).where(PaymentRefund.order_id == loaded.id)).all())
    for refund in refunds:
        notify_refund(db, loaded, refund.id, refund.amount_paise, refund.status)
    return serialize_order(loaded)


def apply_captured_payment(
    db: Session,
    order: Order,
    *,
    payment: Payment,
    remote_payment: dict,
    signature: str | None,
    user_id: UUID | None,
    commit: bool = True,
) -> OrderDetail:
    locked = _load_order(db, order_id=order.id, lock=True)
    if locked is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    if locked.payment_status in {"paid", "partially_refunded", "refunded"} and any(item.status == "captured" for item in locked.payments):
        if commit:
            db.commit()
        loaded = _load_order(db, order_id=locked.id)
        assert loaded is not None
        return serialize_order(loaded)

    payment_row = next((item for item in locked.payments if item.id == payment.id), payment)
    active_reservations = [item for item in locked.reservations if item.status == "active"]
    reservation_held = locked.status == "pending_payment" and bool(active_reservations)
    if not reservation_held:
        if not _rereserve_for_late_payment(db, locked):
            return _record_unfulfillable_capture(db, locked, payment_row, remote_payment=remote_payment, signature=signature)
        locked = _load_order(db, order_id=locked.id, lock=True)
        assert locked is not None
        payment_row = next((item for item in locked.payments if item.id == payment.id), payment_row)

    reservations = [item for item in locked.reservations if item.status == "active"]
    variants = _lock_variants(db, [item.variant_id for item in reservations])
    for reservation in reservations:
        variant = variants.get(reservation.variant_id)
        if variant is None or variant.reserved_quantity < reservation.quantity or variant.stock_quantity < reservation.quantity:
            return _record_unfulfillable_capture(db, locked, payment_row, remote_payment=remote_payment, signature=signature)
        previous = variant.stock_quantity
        variant.stock_quantity = previous - reservation.quantity
        variant.reserved_quantity = max(variant.reserved_quantity - reservation.quantity, 0)
        reservation.status = "consumed"
        record_stock_movement(
            db,
            variant,
            quantity_before=previous,
            quantity_after=variant.stock_quantity,
            reason="sale",
            admin_user_id=None,
            note=f"Paid order {locked.order_number}",
        )

    if locked.coupon_id is not None:
        coupon = db.scalar(select(Coupon).where(Coupon.id == locked.coupon_id).with_for_update())
        redemption = db.scalar(select(CouponRedemption).where(CouponRedemption.order_id == locked.id).with_for_update())
        if coupon is not None and redemption is not None and redemption.status == "reserved":
            coupon.times_used += 1
            redemption.status = "redeemed"

    payment_row.status = "captured"
    payment_row.provider = "razorpay"
    payment_row.razorpay_payment_id = str(remote_payment.get("id") or "") or payment_row.razorpay_payment_id
    payment_row.razorpay_signature = signature
    payment_row.method = str(remote_payment.get("method") or "") or payment_row.method
    payment_row.is_test = get_settings().razorpay_is_test_mode
    payment_row.captured_at = _now()
    payment_row.failure_reason = None
    locked.payment_status = "paid"
    locked.status = "confirmed"
    locked.fulfillment_status = "unfulfilled"
    locked.is_test = payment_row.is_test or locked.is_test
    locked.placed_at = _now()
    locked.reservation_expires_at = None
    _add_event(db, locked, "confirmed", from_status="pending_payment", user_id=user_id, note="Payment captured.")
    if commit:
        db.commit()
        loaded = _load_order(db, order_id=locked.id)
        assert loaded is not None
        from app.modules.notifications.service import notify_online_payment

        notify_online_payment(db, loaded)
        return serialize_order(loaded)
    db.flush()
    loaded = _load_order(db, order_id=locked.id)
    assert loaded is not None
    return serialize_order(loaded)


def confirm_dev_payment(db: Session, user: User, order_number: str) -> OrderDetail:
    if get_settings().is_production:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Not found.")
    order = db.scalar(select(Order).where(Order.order_number == order_number, Order.user_id == user.id))
    if order is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    return confirm_payment(db, order, provider="dev_test", is_test=True, user_id=user.id)


def list_customer_orders(db: Session, user: User, *, page: int, page_size: int) -> OrderListResponse:
    expire_stale_reservations(db)
    db.commit()
    total = db.scalar(select(func.count()).select_from(Order).where(Order.user_id == user.id)) or 0
    orders = db.scalars(
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.payments))
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return OrderListResponse(
        items=[
            OrderSummary(
                id=order.id,
                order_number=order.order_number,
                status=order.status,
                payment_status=order.payment_status,
                fulfillment_status=order.fulfillment_status,
                total_paise=order.total_paise,
                item_count=sum(item.quantity for item in order.items),
                is_test=order.is_test,
                payment_method=order.payment_method,
                created_at=order.created_at,
                placed_at=order.placed_at,
                preview_image_url=order.items[0].image_url if order.items else None,
                preview_name=order.items[0].product_name if order.items else None,
                razorpay_payment_id=next((item.razorpay_payment_id for item in order.payments if item.razorpay_payment_id), None),
            )
            for order in orders
        ],
        page=page,
        page_size=page_size,
        total=total,
    )


def _refresh_verified_refunds(db: Session, order: Order) -> bool:
    from app.modules.payments.service import reconcile_pending_refunds

    return reconcile_pending_refunds(db, order)


def get_customer_order(db: Session, user: User, order_number: str) -> OrderDetail:
    expire_stale_reservations(db)
    db.commit()
    order = _load_order(db, order_number=order_number)
    if order is None or order.user_id != user.id:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    changed = False
    if order.status == "pending_payment" and order.payment_status == "pending":
        from app.modules.payments.service import reconcile_order

        if reconcile_order(db, order):
            changed = True
    if _refresh_verified_refunds(db, order):
        changed = True
    if changed:
        db.commit()
        order = _load_order(db, order_number=order_number)
        assert order is not None
    return serialize_order(order)


CANCEL_REASON_LABELS = {
    "changed_mind": "Changed my mind",
    "ordered_by_mistake": "Ordered by mistake",
    "found_better_price": "Found a better price",
    "delivery_too_slow": "Delivery is too slow",
    "other": "Other",
}


def _start_paid_cancellation_refund(
    db: Session,
    order: Order,
    *,
    actor_user_id: UUID | None,
    reason: str,
    idempotency_key: str | None = None,
) -> None:
    captured = next((item for item in order.payments if item.status == "captured"), None)
    if captured is None or captured.provider != "razorpay" or not captured.razorpay_payment_id:
        return
    from app.modules.payments.service import initiate_cancellation_refund

    initiate_cancellation_refund(
        db,
        order,
        captured,
        actor_user_id=actor_user_id,
        reason=reason,
        idempotency_key=idempotency_key,
    )


def cancel_customer_order(
    db: Session,
    user: User,
    order_number: str,
    payload: CancelOrderRequest,
    idempotency_key: str | None = None,
) -> OrderDetail:
    expire_stale_reservations(db)
    order = db.scalar(select(Order).where(Order.order_number == order_number, Order.user_id == user.id).with_for_update())
    if order is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    loaded = _load_order(db, order_id=order.id, lock=True)
    assert loaded is not None
    if loaded.status == "cancelled":
        _refresh_verified_refunds(db, loaded)
        db.commit()
        refreshed = _load_order(db, order_id=loaded.id)
        assert refreshed is not None
        return serialize_order(refreshed)
    if loaded.status not in CUSTOMER_CANCEL_STATUSES:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "ORDER_NOT_CANCELLABLE", "This order can no longer be cancelled.")
    try:
        _start_paid_cancellation_refund(
            db,
            loaded,
            actor_user_id=user.id,
            reason=f"Customer cancellation: {CANCEL_REASON_LABELS.get(payload.reason, payload.reason)}",
            idempotency_key=idempotency_key,
        )
    except HTTPException:
        db.rollback()
        raise
    loaded = _load_order(db, order_id=order.id, lock=True)
    assert loaded is not None
    label = CANCEL_REASON_LABELS.get(payload.reason, payload.reason)
    note = f"Cancelled by customer. Reason: {label}."
    if payload.comments:
        note = f"{note} {payload.comments}"
    _cancel_order(
        db,
        loaded,
        user_id=user.id,
        note=note[:200],
        reason=payload.reason,
        comments=payload.comments,
    )
    _refresh_verified_refunds(db, loaded)
    db.commit()
    refreshed = _load_order(db, order_id=loaded.id)
    assert refreshed is not None
    from app.modules.notifications.service import notify_cancellation, notify_refund

    notify_cancellation(db, refreshed)
    refunds = list(db.scalars(select(PaymentRefund).where(PaymentRefund.order_id == refreshed.id)).all())
    for refund in refunds:
        notify_refund(db, refreshed, refund.id, refund.amount_paise, refund.status)
    return serialize_order(refreshed)


def list_admin_orders(
    db: Session,
    *,
    page: int,
    page_size: int,
    q: str | None = None,
    status_filter: str | None = None,
    payment_status: str | None = None,
    fulfillment_status: str | None = None,
    is_test: bool | None = None,
    sort: str | None = "newest",
) -> AdminOrderListResponse:
    expire_stale_reservations(db)
    db.commit()
    query = select(Order, User).options(selectinload(Order.payments)).join(User, User.id == Order.user_id)
    count_query = select(func.count()).select_from(Order).join(User, User.id == Order.user_id)
    if q:
        pattern = f"%{q.strip()}%"
        clause = or_(Order.order_number.ilike(pattern), User.email.ilike(pattern), User.full_name.ilike(pattern))
        query = query.where(clause)
        count_query = count_query.where(clause)
    if status_filter:
        query = query.where(Order.status == status_filter)
        count_query = count_query.where(Order.status == status_filter)
    if payment_status:
        query = query.where(Order.payment_status == payment_status)
        count_query = count_query.where(Order.payment_status == payment_status)
    if fulfillment_status:
        query = query.where(Order.fulfillment_status == fulfillment_status)
        count_query = count_query.where(Order.fulfillment_status == fulfillment_status)
    if is_test is not None:
        query = query.where(Order.is_test.is_(is_test))
        count_query = count_query.where(Order.is_test.is_(is_test))

    sort_map = {
        "newest": Order.created_at.desc(),
        "oldest": Order.created_at.asc(),
        "total_desc": Order.total_paise.desc(),
        "total_asc": Order.total_paise.asc(),
        "number_asc": Order.order_number.asc(),
        "number_desc": Order.order_number.desc(),
    }
    query = query.order_by(sort_map.get(sort or "newest", Order.created_at.desc()))
    total = db.scalar(count_query) or 0
    rows = db.execute(query.offset((page - 1) * page_size).limit(page_size)).all()
    return AdminOrderListResponse(
        items=[
            AdminOrderListItem(
                id=order.id,
                order_number=order.order_number,
                customer_name=user.full_name,
                customer_email=user.email,
                status=order.status,
                payment_status=order.payment_status,
                fulfillment_status=order.fulfillment_status,
                total_paise=order.total_paise,
                is_test=order.is_test,
                payment_method=order.payment_method,
                created_at=order.created_at,
                razorpay_payment_id=next((item.razorpay_payment_id for item in order.payments if item.razorpay_payment_id), None),
            )
            for order, user in rows
        ],
        page=page,
        page_size=page_size,
        total=total,
    )


def get_admin_order(db: Session, order_number: str) -> OrderDetail:
    expire_stale_reservations(db)
    db.commit()
    order = _load_order(db, order_number=order_number)
    if order is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    if _refresh_verified_refunds(db, order):
        db.commit()
        order = _load_order(db, order_number=order_number)
        assert order is not None
    return serialize_order(order, include_customer=True)


def update_admin_fulfillment(db: Session, admin: User, order_number: str, payload: AdminFulfillmentUpdate) -> OrderDetail:
    expire_stale_reservations(db)
    order = db.scalar(select(Order).where(Order.order_number == order_number).with_for_update())
    if order is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    loaded = _load_order(db, order_id=order.id, lock=True)
    assert loaded is not None

    if payload.courier_name is not None:
        loaded.courier_name = payload.courier_name
    if payload.tracking_number is not None:
        loaded.tracking_number = payload.tracking_number

    if payload.fulfillment_status == "unfulfilled":
        db.commit()
        refreshed = _load_order(db, order_id=loaded.id)
        assert refreshed is not None
        return serialize_order(refreshed, include_customer=True)

    target = FULFILLMENT_TO_ORDER[payload.fulfillment_status]
    if target == loaded.status:
        db.commit()
        refreshed = _load_order(db, order_id=loaded.id)
        assert refreshed is not None
        return serialize_order(refreshed, include_customer=True)

    allowed = ADMIN_TRANSITIONS.get(loaded.status, set())
    if target not in allowed:
        raise _http_error(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_STATUS_TRANSITION",
            "That order status change is not allowed.",
        )
    if target == "cancelled":
        if loaded.status not in CUSTOMER_CANCEL_STATUSES:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "ORDER_NOT_CANCELLABLE", "This order can no longer be cancelled.")
        try:
            _start_paid_cancellation_refund(
                db,
                loaded,
                actor_user_id=admin.id,
                reason=payload.note or "Cancelled by administrator.",
            )
        except HTTPException:
            db.rollback()
            raise
        loaded = _load_order(db, order_id=order.id, lock=True)
        assert loaded is not None
        _cancel_order(
            db,
            loaded,
            user_id=admin.id,
            note=payload.note or "Cancelled by administrator.",
            reason="administrator",
            comments=payload.note,
        )
    else:
        previous = loaded.status
        loaded.status = target
        loaded.fulfillment_status = payload.fulfillment_status
        _add_event(db, loaded, target, from_status=previous, user_id=admin.id, note=payload.note)
    db.commit()
    refreshed = _load_order(db, order_id=loaded.id)
    assert refreshed is not None
    from app.modules.notifications.service import notify_cancellation, notify_fulfillment, notify_refund

    if refreshed.status == "cancelled":
        notify_cancellation(db, refreshed)
        refunds = list(db.scalars(select(PaymentRefund).where(PaymentRefund.order_id == refreshed.id)).all())
        for refund in refunds:
            notify_refund(db, refreshed, refund.id, refund.amount_paise, refund.status)
    else:
        notify_fulfillment(db, refreshed, refreshed.status)
    return serialize_order(refreshed, include_customer=True)


def collect_cod_payment(
    db: Session,
    admin: User,
    order_number: str,
    payload: CodCollectionRequest,
) -> OrderDetail:
    expire_stale_reservations(db)
    order = db.scalar(select(Order).where(Order.order_number == order_number).with_for_update())
    if order is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Order not found.")
    loaded = _load_order(db, order_id=order.id, lock=True)
    assert loaded is not None
    if loaded.payment_method != "cod":
        raise _http_error(status.HTTP_400_BAD_REQUEST, "COD_COLLECTION_NOT_AVAILABLE", "Only Cash on Delivery orders can be collected this way.")
    if loaded.payment_status == "paid":
        db.commit()
        refreshed = _load_order(db, order_id=loaded.id)
        assert refreshed is not None
        return serialize_order(refreshed, include_customer=True)
    if loaded.status != "delivered":
        raise _http_error(
            status.HTTP_400_BAD_REQUEST,
            "COD_COLLECTION_NOT_READY",
            "Record Cash on Delivery collection after delivery is confirmed.",
        )
    if loaded.payment_status != "pending":
        raise _http_error(status.HTTP_400_BAD_REQUEST, "COD_COLLECTION_NOT_AVAILABLE", "This Cash on Delivery payment cannot be collected.")
    payment = _payment_for(loaded)
    payment.status = "captured"
    payment.provider = "cod"
    payment.method = "cod"
    payment.is_test = False
    payment.captured_at = _now()
    payment.failure_reason = None
    loaded.payment_status = "paid"
    loaded.is_test = False
    from app.modules.payments.service import _audit

    _audit(
        db,
        loaded,
        action="cod_collected",
        actor_user_id=admin.id,
        payment_id=payment.id,
        amount_paise=loaded.total_paise,
        note=payload.note or "Cash on Delivery collected after delivery confirmation.",
    )
    db.commit()
    refreshed = _load_order(db, order_id=loaded.id)
    assert refreshed is not None
    return serialize_order(refreshed, include_customer=True)


def get_admin_store_settings(db: Session) -> StoreSettingsPublic:
    row = get_store_settings(db)
    return StoreSettingsPublic(
        shipping_fee_paise=row.shipping_fee_paise,
        free_shipping_threshold_paise=row.free_shipping_threshold_paise,
        reservation_minutes=row.reservation_minutes,
        low_stock_threshold=row.low_stock_threshold,
        returns_enabled=row.returns_enabled,
        return_window_days=row.return_window_days,
    )


def update_admin_store_settings(db: Session, payload: StoreSettingsUpdate) -> StoreSettingsPublic:
    row = get_store_settings(db)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if value is not None:
            setattr(row, field, value)
    db.commit()
    db.refresh(row)
    return get_admin_store_settings(db)


def dashboard_order_stats(db: Session) -> dict[str, int]:
    expire_stale_reservations(db)
    db.commit()
    order_count = db.scalar(select(func.count()).select_from(Order)) or 0
    pending_payment_count = (
        db.scalar(select(func.count()).select_from(Order).where(Order.status == "pending_payment")) or 0
    )
    pending_payment_amount_paise = (
        db.scalar(
            select(func.coalesce(func.sum(Order.total_paise), 0)).where(
                Order.status == "pending_payment",
                Order.payment_status == "pending",
            )
        )
        or 0
    )
    paid_revenue_paise = (
        db.scalar(
            select(func.coalesce(func.sum(Order.total_paise), 0)).where(
                Order.payment_status.in_(("paid", "partially_refunded", "refunded")),
                Order.status != "cancelled",
                Order.is_test.is_(False),
            )
        )
        or 0
    )
    test_paid_revenue_paise = (
        db.scalar(
            select(func.coalesce(func.sum(Order.total_paise), 0)).where(
                Order.payment_status.in_(("paid", "partially_refunded", "refunded")),
                Order.status != "cancelled",
                Order.is_test.is_(True),
            )
        )
        or 0
    )
    cancelled_order_count = db.scalar(select(func.count()).select_from(Order).where(Order.status == "cancelled")) or 0
    paid_order_count = (
        db.scalar(
            select(func.count()).select_from(Order).where(
                Order.payment_status.in_(("paid", "partially_refunded", "refunded")),
                Order.status != "cancelled",
                Order.is_test.is_(False),
            )
        )
        or 0
    )
    return {
        "order_count": order_count,
        "pending_payment_count": pending_payment_count,
        "pending_payment_amount_paise": int(pending_payment_amount_paise),
        "paid_order_count": paid_order_count,
        "cancelled_order_count": cancelled_order_count,
        "paid_revenue_paise": int(paid_revenue_paise),
        "test_paid_revenue_paise": int(test_paid_revenue_paise),
        "test_order_count": db.scalar(select(func.count()).select_from(Order).where(Order.is_test.is_(True))) or 0,
    }

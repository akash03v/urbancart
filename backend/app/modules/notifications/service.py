from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.email import EmailDeliveryError, OutboundEmail, get_email_sender
from app.modules.notifications.models import NotificationEvent
from app.modules.notifications.templates import branded_email, order_rows
from app.modules.orders.models import Order
from app.modules.returns.models import ReturnRequest
from app.modules.users.models import User

logger = logging.getLogger(__name__)


def _recipient(db: Session, user_id) -> User | None:
    return db.get(User, user_id)


def send_once(
    db: Session,
    *,
    event_key: str,
    event_type: str,
    recipient: str,
    subject: str,
    text: str,
    html: str,
) -> None:
    existing = db.scalar(select(NotificationEvent).where(NotificationEvent.event_key == event_key))
    if existing is not None:
        return
    row = NotificationEvent(
        event_key=event_key,
        event_type=event_type,
        recipient=recipient,
        status="pending",
        provider_accepted=False,
    )
    db.add(row)
    try:
        db.flush()
    except Exception:
        db.rollback()
        return
    try:
        get_email_sender().send(OutboundEmail(to=recipient, subject=subject, text=text, html=html))
        row.status = "accepted_by_provider"
        row.provider_accepted = True
        row.error_message = None
    except EmailDeliveryError as exc:
        row.status = "failed"
        row.provider_accepted = False
        row.error_message = str(exc)[:300]
        logger.warning("UrbanCart email was not accepted for %s: %s", event_key, exc)
    except Exception as exc:  # noqa: BLE001
        row.status = "failed"
        row.provider_accepted = False
        row.error_message = "Email delivery failed."
        logger.warning("UrbanCart email failed for %s: %s", event_key, exc)
    try:
        db.commit()
    except Exception:
        db.rollback()


def notify_order_confirmation(db: Session, order: Order) -> None:
    user = _recipient(db, order.user_id)
    if user is None:
        return
    intro = (
        "Your Cash on Delivery order is confirmed. Payment is due on delivery."
        if order.payment_method == "cod"
        else "Your UrbanCart order has been placed. Complete payment to confirm it."
    )
    text, html = branded_email(
        title="Order confirmation",
        intro=intro,
        rows=order_rows(order),
        footer="This is a demo store message. UrbanCart does not claim inbox delivery from this notice.",
    )
    send_once(
        db,
        event_key=f"order_confirmation:{order.id}",
        event_type="order_confirmation",
        recipient=user.email,
        subject=f"UrbanCart order {order.order_number}",
        text=text,
        html=html,
    )


def notify_online_payment(db: Session, order: Order) -> None:
    if order.payment_method == "cod":
        return
    user = _recipient(db, order.user_id)
    if user is None:
        return
    text, html = branded_email(
        title="Payment received",
        intro="UrbanCart verified your online payment and confirmed the order.",
        rows=order_rows(order),
        footer="This is a demo store message. UrbanCart does not claim inbox delivery from this notice.",
    )
    send_once(
        db,
        event_key=f"online_payment:{order.id}",
        event_type="online_payment",
        recipient=user.email,
        subject=f"Payment received for {order.order_number}",
        text=text,
        html=html,
    )


def notify_fulfillment(db: Session, order: Order, status: str) -> None:
    if status not in {"shipped", "delivered"}:
        return
    user = _recipient(db, order.user_id)
    if user is None:
        return
    rows = order_rows(order)
    if order.courier_name:
        rows.append(("Courier", order.courier_name))
    if order.tracking_number:
        rows.append(("Tracking", order.tracking_number))
    title = "Order shipped" if status == "shipped" else "Order delivered"
    intro = (
        "Your order has been handed to the courier."
        if status == "shipped"
        else "Your order is marked delivered in UrbanCart."
    )
    text, html = branded_email(
        title=title,
        intro=intro,
        rows=rows,
        footer="This is a demo store message. UrbanCart does not claim inbox delivery from this notice.",
    )
    send_once(
        db,
        event_key=f"{status}:{order.id}",
        event_type=status,
        recipient=user.email,
        subject=f"{title}: {order.order_number}",
        text=text,
        html=html,
    )


def notify_cancellation(db: Session, order: Order) -> None:
    user = _recipient(db, order.user_id)
    if user is None:
        return
    text, html = branded_email(
        title="Order cancelled",
        intro="Your UrbanCart order was cancelled.",
        rows=order_rows(order),
        footer="This is a demo store message. UrbanCart does not claim inbox delivery from this notice.",
    )
    send_once(
        db,
        event_key=f"cancelled:{order.id}",
        event_type="cancelled",
        recipient=user.email,
        subject=f"Cancelled order {order.order_number}",
        text=text,
        html=html,
    )


def notify_refund(db: Session, order: Order, refund_id, amount_paise: int, status: str) -> None:
    user = _recipient(db, order.user_id)
    if user is None:
        return
    rows = order_rows(order) + [("Refund amount", f"₹{amount_paise / 100:,.2f}"), ("Refund status", status)]
    text, html = branded_email(
        title="Refund update",
        intro="UrbanCart recorded a refund update for your order.",
        rows=rows,
        footer="This is a demo store message. UrbanCart does not claim inbox delivery from this notice.",
    )
    send_once(
        db,
        event_key=f"refund:{refund_id}:{status}",
        event_type="refund",
        recipient=user.email,
        subject=f"Refund update for {order.order_number}",
        text=text,
        html=html,
    )


def notify_return(db: Session, request: ReturnRequest, event_type: str) -> None:
    user = _recipient(db, request.user_id)
    order = request.order
    if user is None or order is None:
        return
    labels = {
        "return_requested": ("Return request received", "UrbanCart received your return request."),
        "return_approved": ("Return approved", "Your return request was approved and is waiting for inspection."),
        "return_rejected": ("Return rejected", "Your return request was rejected."),
        "return_completed": ("Return completed", "Your return was inspected and the eligible refund was recorded."),
    }
    title, intro = labels.get(event_type, ("Return update", "Your return request was updated."))
    rows = order_rows(order) + [("Return status", request.status), ("Reason", request.reason.replace("_", " "))]
    text, html = branded_email(
        title=title,
        intro=intro,
        rows=rows,
        footer="This is a demo store message. UrbanCart does not claim inbox delivery from this notice.",
    )
    send_once(
        db,
        event_key=f"{event_type}:{request.id}",
        event_type=event_type,
        recipient=user.email,
        subject=f"{title}: {order.order_number}",
        text=text,
        html=html,
    )

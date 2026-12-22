from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.common.rate_limit import reset_rate_limiter
from app.core.database import SessionLocal
from app.main import app
from app.core.email import EmailDeliveryError, set_email_sender
from app.modules.catalog.models import ProductVariant
from app.modules.notifications.models import NotificationEvent
from app.modules.orders.models import Order
from app.modules.payments.models import PaymentRefund
from tests.test_cod_checkout import _place_cod
from tests.test_day8_addresses_checkout_orders import (
    ADDRESS,
    _csrf,
    _login_admin,
    _logout,
    _prepare_customer_bag,
    _register_verified,
)


def _deliver(client: TestClient, order_number: str) -> None:
    _logout(client)
    _login_admin(client)
    for status in ("processing", "shipped", "delivered"):
        payload = {"fulfillment_status": status}
        if status == "shipped":
            payload.update({"courier_name": "Delhivery", "tracking_number": "RET123"})
        updated = client.patch(f"/api/v1/admin/orders/{order_number}/fulfillment", json=payload, headers=_csrf(client))
        assert updated.status_code == 200, updated.text


def _customer_again(client: TestClient) -> dict[str, str]:
    _logout(client)
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "correcthorse"},
        headers=_csrf(client),
    )
    assert response.status_code == 200
    return _csrf(client)


def test_reviews_require_delivery_and_block_duplicates(client: TestClient, mailbox) -> None:
    product, _variant, address, _headers = _prepare_customer_bag(client, mailbox, stock_m=3)
    order = _place_cod(client, address["id"], "review-1")
    blocked = client.post(
        f"/api/v1/products/{product['slug']}/reviews",
        json={"order_id": order["id"], "rating": 5, "body": "The fabric feels excellent."},
        headers=_csrf(client),
    )
    assert blocked.status_code == 400
    assert blocked.json()["error"]["code"] == "REVIEW_NOT_ELIGIBLE"

    _deliver(client, order["order_number"])
    csrf = _customer_again(client)
    created = client.post(
        f"/api/v1/products/{product['slug']}/reviews",
        json={"order_id": order["id"], "rating": 4, "title": "Good shirt", "body": "The fabric feels excellent."},
        headers=csrf,
    )
    assert created.status_code == 201, created.text
    duplicate = client.post(
        f"/api/v1/products/{product['slug']}/reviews",
        json={"order_id": order["id"], "rating": 5, "body": "Trying to review this again."},
        headers=csrf,
    )
    assert duplicate.status_code == 409

    public = client.get(f"/api/v1/products/{product['slug']}/reviews?sort=highest")
    assert public.status_code == 200
    assert public.json()["rating_count"] == 1
    assert public.json()["average_rating"] == 4
    assert public.json()["distribution"]["4"] == 1

    review_id = created.json()["id"]
    edited = client.patch(f"/api/v1/reviews/{review_id}", json={"rating": 5, "body": "Updated after wearing it twice."}, headers=csrf)
    assert edited.status_code == 200
    assert edited.json()["rating"] == 5

    _logout(client)
    other = _register_verified(client, mailbox, "mira@example.com", "Mira Shah")
    stolen = client.patch(f"/api/v1/reviews/{review_id}", json={"rating": 1}, headers=other)
    assert stolen.status_code == 404

    csrf = _customer_again(client)
    deleted = client.delete(f"/api/v1/reviews/{review_id}", headers=csrf)
    assert deleted.status_code == 204
    empty = client.get(f"/api/v1/products/{product['slug']}/reviews")
    assert empty.json()["rating_count"] == 0


def test_admin_can_hide_review_and_customer_cannot_moderate(client: TestClient, mailbox) -> None:
    product, _variant, address, _headers = _prepare_customer_bag(client, mailbox, stock_m=2)
    order = _place_cod(client, address["id"], "review-hide")
    _deliver(client, order["order_number"])
    csrf = _customer_again(client)
    created = client.post(
        f"/api/v1/products/{product['slug']}/reviews",
        json={"order_id": order["id"], "rating": 3, "body": "Average fit but wearable."},
        headers=csrf,
    )
    assert created.status_code == 201, created.text
    forbidden = client.patch(f"/api/v1/admin/reviews/{created.json()['id']}", json={"is_visible": False}, headers=csrf)
    assert forbidden.status_code == 403
    _logout(client)
    admin = _login_admin(client)
    hidden = client.patch(f"/api/v1/admin/reviews/{created.json()['id']}", json={"is_visible": False}, headers=admin)
    assert hidden.status_code == 200
    public = client.get(f"/api/v1/products/{product['slug']}/reviews")
    assert public.json()["rating_count"] == 0
    assert public.json()["items"] == []


def test_cod_return_refunds_locally_and_restores_stock_once(client: TestClient, mailbox) -> None:
    _product, variant_m, address, _headers = _prepare_customer_bag(client, mailbox, stock_m=3, quantity=2)
    order = _place_cod(client, address["id"], "return-cod")
    early = client.post(
        "/api/v1/returns",
        json={
            "order_number": order["order_number"],
            "reason": "wrong_size",
            "items": [{"order_item_id": order["items"][0]["id"], "quantity": 1}],
        },
        headers=_csrf(client),
    )
    assert early.status_code == 400
    _deliver(client, order["order_number"])
    _logout(client)
    admin = _login_admin(client)
    collected = client.post(f"/api/v1/admin/orders/{order['order_number']}/cod-collection", json={}, headers=admin)
    assert collected.status_code == 200, collected.text
    csrf = _customer_again(client)
    created = client.post(
        "/api/v1/returns",
        json={
            "order_number": order["order_number"],
            "reason": "wrong_size",
            "comments": "The medium is tight.",
            "items": [{"order_item_id": order["items"][0]["id"], "quantity": 1}],
        },
        headers=csrf,
    )
    assert created.status_code == 201, created.text
    duplicate = client.post(
        "/api/v1/returns",
        json={
            "order_number": order["order_number"],
            "reason": "wrong_size",
            "items": [{"order_item_id": order["items"][0]["id"], "quantity": 2}],
        },
        headers=csrf,
    )
    assert duplicate.status_code == 400

    request_id = created.json()["id"]
    _logout(client)
    admin = _login_admin(client)
    assert client.post(f"/api/v1/admin/returns/{request_id}", json={"action": "approve"}, headers=admin).status_code == 200
    assert client.post(f"/api/v1/admin/returns/{request_id}", json={"action": "inspect"}, headers=admin).status_code == 200
    completed = client.post(f"/api/v1/admin/returns/{request_id}", json={"action": "complete", "note": "Inspected"}, headers=admin)
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"
    assert completed.json()["inventory_restored"] is True
    replay = client.post(f"/api/v1/admin/returns/{request_id}", json={"action": "complete"}, headers=admin)
    assert replay.status_code == 200
    analytics = client.get("/api/v1/admin/analytics?granularity=day")
    assert analytics.status_code == 200
    assert analytics.json()["refunded_paise"] >= 1
    dashboard = client.get("/api/v1/admin/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["paid_revenue_paise"] >= order["total_paise"]

    db: Session = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 2
        refunds = db.query(PaymentRefund).all()
        assert len(refunds) == 1
        assert refunds[0].razorpay_refund_id is None
        assert refunds[0].status == "processed"
        assert refunds[0].amount_paise == created.json()["refund_amount_paise"]
    finally:
        db.close()


def test_second_cod_return_refunds_after_partial_refund(client: TestClient, mailbox) -> None:
    _product, variant_m, address, _headers = _prepare_customer_bag(client, mailbox, stock_m=4, quantity=2)
    order = _place_cod(client, address["id"], "return-cod-partial")
    _deliver(client, order["order_number"])
    collected = client.post(f"/api/v1/admin/orders/{order['order_number']}/cod-collection", json={}, headers=_csrf(client))
    assert collected.status_code == 200, collected.text
    csrf = _customer_again(client)
    first = client.post(
        "/api/v1/returns",
        json={
            "order_number": order["order_number"],
            "reason": "wrong_size",
            "items": [{"order_item_id": order["items"][0]["id"], "quantity": 1}],
        },
        headers=csrf,
    )
    assert first.status_code == 201, first.text
    first_id = first.json()["id"]
    _logout(client)
    admin = _login_admin(client)
    assert client.post(f"/api/v1/admin/returns/{first_id}", json={"action": "approve"}, headers=admin).status_code == 200
    assert client.post(f"/api/v1/admin/returns/{first_id}", json={"action": "inspect"}, headers=admin).status_code == 200
    assert client.post(f"/api/v1/admin/returns/{first_id}", json={"action": "complete"}, headers=admin).status_code == 200

    csrf = _customer_again(client)
    second = client.post(
        "/api/v1/returns",
        json={
            "order_number": order["order_number"],
            "reason": "changed_mind",
            "items": [{"order_item_id": order["items"][0]["id"], "quantity": 1}],
        },
        headers=csrf,
    )
    assert second.status_code == 201, second.text
    second_id = second.json()["id"]
    forbidden = client.post(f"/api/v1/admin/returns/{second_id}", json={"action": "approve"}, headers=csrf)
    assert forbidden.status_code == 403
    _logout(client)
    other = _register_verified(client, mailbox, "mira@example.com", "Mira Shah")
    stolen = client.get(f"/api/v1/returns/{first_id}", headers=other)
    assert stolen.status_code == 404

    _logout(client)
    reset_rate_limiter()
    admin = _login_admin(client)
    assert client.post(f"/api/v1/admin/returns/{second_id}", json={"action": "approve"}, headers=admin).status_code == 200
    assert client.post(f"/api/v1/admin/returns/{second_id}", json={"action": "inspect"}, headers=admin).status_code == 200
    completed = client.post(f"/api/v1/admin/returns/{second_id}", json={"action": "complete"}, headers=admin)
    assert completed.status_code == 200, completed.text

    db: Session = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 4
        refunds = db.query(PaymentRefund).order_by(PaymentRefund.created_at).all()
        assert len(refunds) == 2
        assert all(item.razorpay_refund_id is None and item.status == "processed" for item in refunds)
        stored = db.query(Order).one()
        assert stored.payment_status in {"partially_refunded", "refunded"}
        assert sum(item.amount_paise for item in refunds) == first.json()["refund_amount_paise"] + second.json()["refund_amount_paise"]
    finally:
        db.close()


def test_receipt_requires_ownership_and_is_labelled_demo(client: TestClient, mailbox) -> None:
    _product, _variant, address, _headers = _prepare_customer_bag(client, mailbox, stock_m=2)
    order = _place_cod(client, address["id"], "receipt-1")
    receipt = client.get(f"/api/v1/orders/{order['order_number']}/receipt")
    assert receipt.status_code == 200
    assert receipt.headers["content-type"].startswith("application/pdf")
    assert b"DEMO / TEST RECEIPT" in receipt.content
    assert b"GST" in receipt.content
    _logout(client)
    other = _register_verified(client, mailbox, "mira@example.com", "Mira Shah")
    blocked = client.get(f"/api/v1/orders/{order['order_number']}/receipt", headers=other)
    assert blocked.status_code == 404


def test_analytics_are_admin_only_and_separate_cod(client: TestClient, mailbox) -> None:
    _product, _variant, address, _headers = _prepare_customer_bag(client, mailbox, stock_m=2)
    _place_cod(client, address["id"], "analytics-cod")
    forbidden = client.get("/api/v1/admin/analytics")
    assert forbidden.status_code == 403
    _logout(client)
    _login_admin(client)
    analytics = client.get("/api/v1/admin/analytics?granularity=day")
    assert analytics.status_code == 200, analytics.text
    body = analytics.json()
    assert body["total_orders"] >= 1
    assert body["uncollected_cod_paise"] > 0
    assert body["paid_revenue_paise"] == 0
    unauthenticated = TestClient(app)
    assert unauthenticated.get("/api/v1/admin/analytics").status_code == 401


def test_notifications_do_not_block_checkout_and_are_not_duplicated(client: TestClient, mailbox) -> None:
    class Boom:
        def send(self, message) -> None:
            raise EmailDeliveryError("provider unavailable")

    _product, _variant, address, _headers = _prepare_customer_bag(client, mailbox, stock_m=2)
    set_email_sender(Boom())
    order = _place_cod(client, address["id"], "mail-fail")
    assert order["status"] == "confirmed"
    replay = _place_cod(client, address["id"], "mail-fail")
    assert replay["order_number"] == order["order_number"]
    db: Session = SessionLocal()
    try:
        events = db.query(NotificationEvent).filter(NotificationEvent.event_type == "order_confirmation").all()
        assert len(events) == 1
        assert events[0].status == "failed"
        stored = db.query(Order).one()
        assert stored.status == "confirmed"
    finally:
        db.close()
        set_email_sender(mailbox)

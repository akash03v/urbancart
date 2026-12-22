from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.modules.catalog.models import ProductVariant
from app.modules.coupons.models import Coupon
from app.modules.orders.models import Order
from app.modules.payments.models import Payment, PaymentAuditEvent, PaymentRefund
from tests.test_day8_addresses_checkout_orders import (
    ADDRESS,
    _coupon_payload,
    _create_published_product,
    _csrf,
    _login_admin,
    _logout,
    _prepare_customer_bag,
    _register_verified,
)
from tests.test_day9_razorpay_payments import _place, _start, _verify, razorpay_gateway
from tests.fakes import FakeRazorpayGateway


def _place_cod(client: TestClient, address_id: str, key: str) -> dict:
    placed = client.post(
        "/api/v1/checkout",
        json={"address_id": address_id, "payment_method": "cod"},
        headers={**_csrf(client), "Idempotency-Key": key},
    )
    assert placed.status_code == 201, placed.text
    return placed.json()


def test_cod_checkout_confirms_without_marking_paid(client: TestClient, mailbox) -> None:
    _, variant_m, address, _csrf_headers = _prepare_customer_bag(client, mailbox, stock_m=3)
    order = _place_cod(client, address["id"], "cod-1")
    assert order["payment_method"] == "cod"
    assert order["status"] == "confirmed"
    assert order["payment_status"] == "pending"
    assert order["payment_due_on_delivery"] is True
    assert order["can_pay"] is False
    assert order["payment"]["provider"] == "cod"
    assert order["payment"]["status"] == "created"
    assert order["reservation_expires_at"] is None

    replay = _place_cod(client, address["id"], "cod-1")
    assert replay["order_number"] == order["order_number"]

    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 2
        assert variant.reserved_quantity == 0
        assert db.query(Order).count() == 1
        payment = db.query(Payment).one()
        assert payment.provider == "cod"
        assert payment.status == "created"
    finally:
        db.close()

    blocked_pay = client.post(f"/api/v1/orders/{order['order_number']}/pay", headers=_csrf(client))
    assert blocked_pay.status_code == 400
    assert blocked_pay.json()["error"]["code"] == "COD_NOT_PAYABLE"
    blocked_verify = client.post(
        "/api/v1/payments/verify",
        json={
            "order_number": order["order_number"],
            "razorpay_order_id": "order_cod123",
            "razorpay_payment_id": "pay_cod123",
            "razorpay_signature": "signature",
        },
        headers=_csrf(client),
    )
    assert blocked_verify.status_code == 400
    assert blocked_verify.json()["error"]["code"] == "COD_NOT_PAYABLE"


def test_cod_coupon_is_redeemed_once_and_cancel_restores_stock(client: TestClient, mailbox) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf, stock_m=3, price=199900)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    coupon = client.post("/api/v1/admin/coupons", json=_coupon_payload(usage_limit=5), headers=csrf)
    assert coupon.status_code == 201
    _logout(client)

    _register_verified(client, mailbox, "asha@example.com", "Asha Mehta")
    address = client.post("/api/v1/users/me/addresses", json=ADDRESS, headers=_csrf(client)).json()
    client.post("/api/v1/cart/items", json={"variant_id": variant_m["id"], "quantity": 1}, headers=_csrf(client))
    applied = client.post("/api/v1/cart/coupon", json={"code": "WELCOME10"}, headers=_csrf(client))
    assert applied.status_code == 200, applied.text
    order = _place_cod(client, address["id"], "cod-coupon")
    assert order["discount_paise"] == 19990

    db = SessionLocal()
    try:
        stored = db.get(Coupon, coupon.json()["id"])
        assert stored is not None
        assert stored.times_used == 1
    finally:
        db.close()

    cancelled = client.post(
        f"/api/v1/orders/{order['order_number']}/cancel",
        json={"reason": "changed_mind"},
        headers=_csrf(client),
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled.json()["refunds"] == []
    assert cancelled.json()["payment_due_on_delivery"] is False

    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        stored = db.get(Coupon, coupon.json()["id"])
        assert variant is not None and stored is not None
        assert variant.stock_quantity == 3
        assert stored.times_used == 0
        assert db.query(PaymentRefund).count() == 0
    finally:
        db.close()


def test_cod_delivery_collection_audit_and_revenue(client: TestClient, mailbox) -> None:
    _, variant_m, address, _csrf_headers = _prepare_customer_bag(client, mailbox, stock_m=2)
    order = _place_cod(client, address["id"], "cod-deliver")
    _logout(client)
    admin = _login_admin(client)

    too_early = client.post(f"/api/v1/admin/orders/{order['order_number']}/cod-collection", json={}, headers=admin)
    assert too_early.status_code == 400
    assert too_early.json()["error"]["code"] == "COD_COLLECTION_NOT_READY"

    dashboard_before = client.get("/api/v1/admin/dashboard")
    assert dashboard_before.status_code == 200
    revenue_before = dashboard_before.json()["paid_revenue_paise"]

    for status in ("processing", "shipped", "delivered"):
        payload = {"fulfillment_status": status}
        if status == "shipped":
            payload.update({"courier_name": "Delhivery", "tracking_number": "COD123"})
        updated = client.patch(f"/api/v1/admin/orders/{order['order_number']}/fulfillment", json=payload, headers=_csrf(client))
        assert updated.status_code == 200, updated.text

    delivered = client.get(f"/api/v1/admin/orders/{order['order_number']}")
    assert delivered.json()["can_collect_cod"] is True
    assert delivered.json()["payment_status"] == "pending"

    collected = client.post(
        f"/api/v1/admin/orders/{order['order_number']}/cod-collection",
        json={"note": "Cash received at the door"},
        headers=_csrf(client),
    )
    assert collected.status_code == 200, collected.text
    assert collected.json()["payment_status"] == "paid"
    assert collected.json()["payment"]["status"] == "captured"
    assert collected.json()["can_collect_cod"] is False
    assert any(item["action"] == "cod_collected" for item in collected.json()["payment_audit"])

    replay = client.post(f"/api/v1/admin/orders/{order['order_number']}/cod-collection", json={}, headers=_csrf(client))
    assert replay.status_code == 200
    assert replay.json()["payment_status"] == "paid"

    dashboard_after = client.get("/api/v1/admin/dashboard")
    assert dashboard_after.json()["paid_revenue_paise"] == revenue_before + order["total_paise"]

    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 1
        assert db.query(PaymentAuditEvent).filter(PaymentAuditEvent.action == "cod_collected").count() == 1
    finally:
        db.close()


def test_cod_collection_and_online_checkout_authorization(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    _, variant_m, address, csrf = _prepare_customer_bag(client, mailbox)
    online = _place(client, address["id"], "online-still")
    assert online["payment_method"] == "razorpay"
    assert online["status"] == "pending_payment"
    started = _start(client, online["order_number"])
    remote = razorpay_gateway.add_payment(order_id=started["razorpay_order_id"], amount=online["total_paise"])
    verified = _verify(client, online["order_number"], razorpay_gateway, remote)
    assert verified.status_code == 200, verified.text
    assert verified.json()["payment_status"] == "paid"

    added = client.post("/api/v1/cart/items", json={"variant_id": variant_m["id"], "quantity": 1}, headers=_csrf(client))
    assert added.status_code == 200, added.text

    cod = _place_cod(client, address["id"], "cod-auth")
    customer_collect = client.post(
        f"/api/v1/admin/orders/{cod['order_number']}/cod-collection",
        json={},
        headers=_csrf(client),
    )
    assert customer_collect.status_code == 403

    anonymous = TestClient(client.app)
    anonymous.get("/api/v1/auth/csrf")
    denied = anonymous.post(
        f"/api/v1/admin/orders/{cod['order_number']}/cod-collection",
        json={},
        headers={"X-CSRF-Token": anonymous.cookies.get("urbancart_csrf")},
    )
    assert denied.status_code in {401, 403}

    _logout(client)
    _register_verified(client, mailbox, "mira@example.com", "Mira Shah")
    hidden = client.get(f"/api/v1/orders/{cod['order_number']}")
    assert hidden.status_code == 404

    _logout(client)
    client.post("/api/v1/auth/login", json={"email": "asha@example.com", "password": "correcthorse"}, headers=_csrf(client))
    invalid = client.post(
        "/api/v1/checkout",
        json={"address_id": address["id"], "payment_method": "wallet"},
        headers=_csrf(client),
    )
    assert invalid.status_code == 422

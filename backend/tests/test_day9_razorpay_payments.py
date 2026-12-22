import hashlib
import hmac
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.main import app
from app.modules.catalog.models import ProductVariant
from app.modules.coupons.models import Coupon
from app.modules.orders.models import Order
from app.modules.payments.gateway import set_gateway
from app.modules.payments.models import Payment, PaymentRefund, PaymentWebhookEvent
from tests.fakes import FakeRazorpayGateway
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

TEST_KEY_ID = "rzp_test_urbancart"
TEST_KEY_SECRET = "test_razorpay_secret"
TEST_WEBHOOK_SECRET = "test_webhook_secret"


@pytest.fixture
def razorpay_gateway(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("RAZORPAY_KEY_ID", TEST_KEY_ID)
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", TEST_KEY_SECRET)
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", TEST_WEBHOOK_SECRET)
    monkeypatch.setenv("RAZORPAY_MODE", "test")
    get_settings.cache_clear()
    gateway = FakeRazorpayGateway(key_secret=TEST_KEY_SECRET, webhook_secret=TEST_WEBHOOK_SECRET)
    set_gateway(gateway)
    yield gateway
    set_gateway(None)
    get_settings.cache_clear()


def _place(client: TestClient, address_id: str, key: str) -> dict:
    placed = client.post("/api/v1/checkout", json={"address_id": address_id}, headers={**_csrf(client), "Idempotency-Key": key})
    assert placed.status_code == 201, placed.text
    return placed.json()


def _start(client: TestClient, order_number: str) -> dict:
    started = client.post(f"/api/v1/orders/{order_number}/pay", headers=_csrf(client))
    assert started.status_code == 200, started.text
    return started.json()


def _verify(client: TestClient, order_number: str, gateway: FakeRazorpayGateway, payment: dict, signature: str | None = None):
    return client.post(
        "/api/v1/payments/verify",
        json={
            "order_number": order_number,
            "razorpay_order_id": payment["order_id"],
            "razorpay_payment_id": payment["id"],
            "razorpay_signature": signature or gateway.sign_payment(payment["order_id"], payment["id"]),
        },
        headers=_csrf(client),
    )


def test_missing_credentials_block_pay_without_faking_success(client: TestClient, mailbox) -> None:
    _, _, address, csrf = _prepare_customer_bag(client, mailbox)
    order = _place(client, address["id"], "no-keys")
    blocked = client.post(f"/api/v1/orders/{order['order_number']}/pay", headers=csrf)
    assert blocked.status_code == 503
    assert blocked.json()["error"]["code"] == "PAYMENTS_NOT_CONFIGURED"
    pending = client.get(f"/api/v1/orders/{order['order_number']}")
    assert pending.json()["payment_status"] == "pending"
    assert pending.json()["razorpay_ready"] is False
    assert pending.json()["payment"]["is_test"] is True
    assert pending.json()["is_test"] is False


def test_successful_verify_captures_once_and_consumes_stock(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    product, variant_m, address, csrf = _prepare_customer_bag(client, mailbox)
    order = _place(client, address["id"], "pay-ok")
    started = _start(client, order["order_number"])
    assert started["amount_paise"] == order["total_paise"]
    assert started["currency"] == "INR"
    assert started["razorpay_key_id"] == TEST_KEY_ID
    assert started["is_test"] is True
    assert razorpay_gateway.created_amounts == [order["total_paise"]]
    remote = razorpay_gateway.add_payment(order_id=started["razorpay_order_id"], amount=order["total_paise"], method="upi")

    verified = _verify(client, order["order_number"], razorpay_gateway, remote)
    assert verified.status_code == 200, verified.text
    body = verified.json()
    assert body["status"] == "confirmed"
    assert body["payment_status"] == "paid"
    assert body["is_test"] is True
    assert body["payment"]["razorpay_payment_id"] == remote["id"]
    assert body["payment"]["method"] == "upi"

    again = _verify(client, order["order_number"], razorpay_gateway, remote)
    assert again.status_code == 200
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 3
        assert variant.reserved_quantity == 0
        captured = db.query(Payment).filter(Payment.status == "captured").all()
        assert len(captured) == 1
    finally:
        db.close()


def test_invalid_signature_amount_tamper_and_order_mismatch(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    _, variant_m, address, csrf = _prepare_customer_bag(client, mailbox)
    order = _place(client, address["id"], "pay-bad")
    started = _start(client, order["order_number"])
    remote = razorpay_gateway.add_payment(
        order_id=started["razorpay_order_id"],
        amount=order["total_paise"],
        status_value="failed",
    )

    bad_sig = _verify(client, order["order_number"], razorpay_gateway, remote, signature="0" * 64)
    assert bad_sig.status_code == 400
    assert bad_sig.json()["error"]["code"] == "PAYMENT_SIGNATURE_INVALID"

    tampered = razorpay_gateway.add_payment(order_id=started["razorpay_order_id"], amount=1, payment_id="pay_tamperedamount")
    amount = _verify(client, order["order_number"], razorpay_gateway, tampered)
    assert amount.status_code == 400
    assert amount.json()["error"]["code"] == "PAYMENT_AMOUNT_MISMATCH"

    mismatch = client.post(
        "/api/v1/payments/verify",
        json={
            "order_number": order["order_number"],
            "razorpay_order_id": "order_not_ours",
            "razorpay_payment_id": remote["id"],
            "razorpay_signature": razorpay_gateway.sign_payment(started["razorpay_order_id"], remote["id"]),
        },
        headers=_csrf(client),
    )
    assert mismatch.status_code == 400
    pending = client.get(f"/api/v1/orders/{order['order_number']}")
    assert pending.json()["payment_status"] == "pending"
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 4
        assert variant.reserved_quantity == 1
    finally:
        db.close()


def test_failed_payment_allows_retry(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    _, variant_m, address, csrf = _prepare_customer_bag(client, mailbox)
    order = _place(client, address["id"], "pay-retry")
    started = _start(client, order["order_number"])
    failed = client.post(
        "/api/v1/payments/failure",
        json={"order_number": order["order_number"], "razorpay_order_id": started["razorpay_order_id"], "reason": "UPI PIN failed"},
        headers=_csrf(client),
    )
    assert failed.status_code == 200
    assert failed.json()["status"] == "pending_payment"
    retried = client.post(f"/api/v1/orders/{order['order_number']}/retry-payment", headers=_csrf(client))
    assert retried.status_code == 200, retried.text
    remote = razorpay_gateway.add_payment(order_id=retried.json()["razorpay_order_id"], amount=order["total_paise"], method="card")
    verified = _verify(client, order["order_number"], razorpay_gateway, remote)
    assert verified.status_code == 200
    assert verified.json()["payment_status"] == "paid"
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 3
    finally:
        db.close()


def test_webhook_success_duplicate_and_invalid_signature(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    _, variant_m, address, _csrf_headers = _prepare_customer_bag(client, mailbox)
    order = _place(client, address["id"], "pay-hook")
    started = _start(client, order["order_number"])
    remote = razorpay_gateway.add_payment(order_id=started["razorpay_order_id"], amount=order["total_paise"], method="netbanking")
    payload = {
        "event": "payment.captured",
        "payload": {"payment": {"entity": remote}},
    }
    raw = json.dumps(payload, separators=(",", ":")).encode()
    invalid = client.post(
        "/api/v1/payments/webhook/razorpay",
        content=raw,
        headers={"X-Razorpay-Signature": "deadbeef", "X-Razorpay-Event-Id": "evt_invalid", "Content-Type": "application/json"},
    )
    assert invalid.status_code == 400

    headers = {
        "X-Razorpay-Signature": razorpay_gateway.sign_webhook(raw),
        "X-Razorpay-Event-Id": "evt_capture_1",
        "Content-Type": "application/json",
    }
    first = client.post("/api/v1/payments/webhook/razorpay", content=raw, headers=headers)
    assert first.status_code == 200, first.text
    second = client.post("/api/v1/payments/webhook/razorpay", content=raw, headers=headers)
    assert second.status_code == 200
    assert second.json()["status"] == "duplicate"

    paid = client.get(f"/api/v1/orders/{order['order_number']}")
    assert paid.json()["payment_status"] == "paid"
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 3
        events = db.query(PaymentWebhookEvent).all()
        assert len(events) == 1
    finally:
        db.close()


def test_out_of_order_failed_then_captured_webhook(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    _, _, address, _ = _prepare_customer_bag(client, mailbox)
    order = _place(client, address["id"], "pay-order")
    started = _start(client, order["order_number"])
    failed_payment = razorpay_gateway.add_payment(
        order_id=started["razorpay_order_id"],
        amount=order["total_paise"],
        status_value="failed",
        payment_id="pay_failed_first",
    )
    captured = razorpay_gateway.add_payment(
        order_id=started["razorpay_order_id"],
        amount=order["total_paise"],
        payment_id="pay_captured_later",
    )
    failed_body = json.dumps({"event": "payment.failed", "payload": {"payment": {"entity": failed_payment}}}, separators=(",", ":")).encode()
    captured_body = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": captured}}}, separators=(",", ":")).encode()
    captured_first = client.post(
        "/api/v1/payments/webhook/razorpay",
        content=captured_body,
        headers={
            "X-Razorpay-Signature": razorpay_gateway.sign_webhook(captured_body),
            "X-Razorpay-Event-Id": "evt_cap",
            "Content-Type": "application/json",
        },
    )
    assert captured_first.status_code == 200, captured_first.text
    failed_later = client.post(
        "/api/v1/payments/webhook/razorpay",
        content=failed_body,
        headers={
            "X-Razorpay-Signature": razorpay_gateway.sign_webhook(failed_body),
            "X-Razorpay-Event-Id": "evt_fail",
            "Content-Type": "application/json",
        },
    )
    assert failed_later.status_code == 200
    paid = client.get(f"/api/v1/orders/{order['order_number']}")
    assert paid.json()["payment_status"] == "paid"
    assert paid.json()["status"] == "confirmed"


def test_concurrent_verify_does_not_consume_stock_twice(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    _, variant_m, address, csrf = _prepare_customer_bag(client, mailbox)
    order = _place(client, address["id"], "pay-concurrent")
    started = _start(client, order["order_number"])
    remote = razorpay_gateway.add_payment(order_id=started["razorpay_order_id"], amount=order["total_paise"])
    cookies = {cookie.name: cookie.value for cookie in client.cookies.jar}
    signature = razorpay_gateway.sign_payment(remote["order_id"], remote["id"])

    def verify_once() -> int:
        local = TestClient(app)
        for name, value in cookies.items():
            local.cookies.set(name, value)
        response = local.post(
            "/api/v1/payments/verify",
            json={
                "order_number": order["order_number"],
                "razorpay_order_id": remote["order_id"],
                "razorpay_payment_id": remote["id"],
                "razorpay_signature": signature,
            },
            headers={"X-CSRF-Token": cookies["urbancart_csrf"]},
        )
        return response.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: verify_once(), range(2)))
    assert results == [200, 200]
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 3
        assert db.query(Payment).filter(Payment.status == "captured").count() == 1
    finally:
        db.close()


def test_late_payment_after_expiry_without_stock_refunds(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    csrf_admin = _login_admin(client)
    product = _create_published_product(client, csrf_admin, stock_m=1)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    _logout(client)
    csrf = _register_verified(client, mailbox, "asha@example.com", "Asha Mehta")
    address = client.post("/api/v1/users/me/addresses", json=ADDRESS, headers=csrf).json()
    client.post("/api/v1/cart/items", json={"variant_id": variant_m["id"], "quantity": 1}, headers=_csrf(client))
    order = _place(client, address["id"], "late-pay")
    started = _start(client, order["order_number"])

    db = SessionLocal()
    try:
        stored = db.query(Order).filter(Order.order_number == order["order_number"]).one()
        stored.reservation_expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()
    finally:
        db.close()

    listed = client.get("/api/v1/orders")
    assert listed.json()["items"][0]["status"] == "cancelled"

    _logout(client)
    other = _register_verified(client, mailbox, "mira@example.com", "Mira Shah")
    other_address = client.post("/api/v1/users/me/addresses", json={**ADDRESS, "recipient_name": "Mira Shah"}, headers=other).json()
    client.post("/api/v1/cart/items", json={"variant_id": variant_m["id"], "quantity": 1}, headers=_csrf(client))
    second = _place(client, other_address["id"], "took-stock")
    assert second["status"] == "pending_payment"

    _logout(client)
    client.post("/api/v1/auth/login", json={"email": "asha@example.com", "password": "correcthorse"}, headers=_csrf(client))
    remote = razorpay_gateway.add_payment(order_id=started["razorpay_order_id"], amount=order["total_paise"])
    verified = _verify(client, order["order_number"], razorpay_gateway, remote)
    assert verified.status_code == 200, verified.text
    body = verified.json()
    assert body["status"] == "cancelled"
    assert body["payment"]["status"] == "captured"
    assert body["payment_status"] in {"paid", "refunded"}
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 1
        refunds = db.query(PaymentRefund).all()
        assert len(refunds) == 1
        stored = db.query(Order).filter(Order.order_number == order["order_number"]).one()
        assert stored.status == "cancelled"
    finally:
        db.close()


def test_late_payment_rereserves_when_stock_remains(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    _, variant_m, address, csrf = _prepare_customer_bag(client, mailbox, stock_m=1)
    order = _place(client, address["id"], "late-ok")
    started = _start(client, order["order_number"])
    db = SessionLocal()
    try:
        stored = db.query(Order).filter(Order.order_number == order["order_number"]).one()
        stored.reservation_expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()
    finally:
        db.close()
    remote = razorpay_gateway.add_payment(order_id=started["razorpay_order_id"], amount=order["total_paise"])
    verified = _verify(client, order["order_number"], razorpay_gateway, remote)
    assert verified.status_code == 200, verified.text
    assert verified.json()["status"] == "confirmed"
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 0
        assert variant.reserved_quantity == 0
    finally:
        db.close()


def test_admin_partial_and_duplicate_refunds(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    _, variant_m, address, csrf = _prepare_customer_bag(client, mailbox)
    order = _place(client, address["id"], "refund-me")
    started = _start(client, order["order_number"])
    remote = razorpay_gateway.add_payment(order_id=started["razorpay_order_id"], amount=order["total_paise"])
    verified = _verify(client, order["order_number"], razorpay_gateway, remote)
    assert verified.status_code == 200
    _logout(client)
    admin = _login_admin(client)
    forbidden_amount = client.post(
        f"/api/v1/admin/orders/{order['order_number']}/refunds",
        json={"amount_paise": order["total_paise"] + 1, "reason": "Too much"},
        headers=admin,
    )
    assert forbidden_amount.status_code == 400

    partial = client.post(
        f"/api/v1/admin/orders/{order['order_number']}/refunds",
        json={"amount_paise": 1000, "reason": "Goodwill"},
        headers={**admin, "Idempotency-Key": "refund-1"},
    )
    assert partial.status_code == 200, partial.text
    assert partial.json()["payment_status"] == "partially_refunded"
    replay = client.post(
        f"/api/v1/admin/orders/{order['order_number']}/refunds",
        json={"amount_paise": 1000, "reason": "Goodwill"},
        headers={**_csrf(client), "Idempotency-Key": "refund-1"},
    )
    assert replay.status_code == 200
    assert replay.json()["payment"]["amount_refunded_paise"] == 1000

    rest = client.post(
        f"/api/v1/admin/orders/{order['order_number']}/refunds",
        json={"reason": "Remainder", "cancel_order": True},
        headers=_csrf(client),
    )
    assert rest.status_code == 200, rest.text
    assert rest.json()["payment_status"] == "refunded"
    assert rest.json()["status"] == "cancelled"
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 4
    finally:
        db.close()


def test_coupon_redeemed_once_after_verify(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf, stock_m=3, price=199900)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    coupon = client.post("/api/v1/admin/coupons", json=_coupon_payload(usage_limit=5), headers=csrf)
    assert coupon.status_code == 201
    _logout(client)
    csrf = _register_verified(client, mailbox, "asha@example.com", "Asha Mehta")
    address = client.post("/api/v1/users/me/addresses", json=ADDRESS, headers=csrf).json()
    client.post("/api/v1/cart/items", json={"variant_id": variant_m["id"], "quantity": 1}, headers=_csrf(client))
    client.post("/api/v1/cart/coupon", json={"code": "WELCOME10"}, headers=_csrf(client))
    order = _place(client, address["id"], "coupon-pay")
    started = _start(client, order["order_number"])
    remote = razorpay_gateway.add_payment(order_id=started["razorpay_order_id"], amount=order["total_paise"])
    first = _verify(client, order["order_number"], razorpay_gateway, remote)
    second = _verify(client, order["order_number"], razorpay_gateway, remote)
    assert first.status_code == 200
    assert second.status_code == 200
    db = SessionLocal()
    try:
        stored = db.get(Coupon, coupon.json()["id"])
        assert stored is not None
        assert stored.times_used == 1
    finally:
        db.close()


def test_live_mode_is_not_activated_automatically(client: TestClient, mailbox, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAZORPAY_KEY_ID", "rzp_live_should_not_run")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", "live_secret")
    monkeypatch.setenv("RAZORPAY_MODE", "test")
    get_settings.cache_clear()
    _, _, address, csrf = _prepare_customer_bag(client, mailbox)
    order = _place(client, address["id"], "live-block")
    blocked = client.post(f"/api/v1/orders/{order['order_number']}/pay", headers=csrf)
    assert blocked.status_code == 503
    assert blocked.json()["error"]["code"] == "PAYMENTS_MODE_MISMATCH"
    get_settings.cache_clear()


def test_webhook_uses_raw_body_hmac(razorpay_gateway: FakeRazorpayGateway) -> None:
    body = b'{"event":"payment.captured"}'
    signature = razorpay_gateway.sign_webhook(body)
    expected = hmac.new(TEST_WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    assert signature == expected

from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.modules.catalog.models import ProductVariant
from app.modules.orders.models import Order
from app.modules.payments.models import PaymentRefund
from tests.fakes import FakeRazorpayGateway
from tests.test_day8_addresses_checkout_orders import (
    ADDRESS,
    _csrf,
    _login_admin,
    _logout,
    _prepare_customer_bag,
    _register_verified,
)
from tests.test_day9_razorpay_payments import _place, _start, _verify, razorpay_gateway


CANCEL_BODY = {"reason": "changed_mind", "comments": "Need a different size later."}


def _cancel(client: TestClient, order_number: str, body: dict | None = None, key: str | None = None):
    headers = {**_csrf(client)}
    if key:
        headers["Idempotency-Key"] = key
    return client.post(f"/api/v1/orders/{order_number}/cancel", json=body or CANCEL_BODY, headers=headers)


def _pay(client: TestClient, gateway: FakeRazorpayGateway, order: dict) -> dict:
    started = _start(client, order["order_number"])
    remote = gateway.add_payment(order_id=started["razorpay_order_id"], amount=order["total_paise"])
    verified = _verify(client, order["order_number"], gateway, remote)
    assert verified.status_code == 200, verified.text
    return verified.json()


def test_unpaid_cancellation_requires_reason_and_releases_reservation(client: TestClient, mailbox) -> None:
    _, variant_m, address, csrf = _prepare_customer_bag(client, mailbox, stock_m=3)
    order = _place(client, address["id"], "unpaid-cancel")
    missing = client.post(f"/api/v1/orders/{order['order_number']}/cancel", headers=csrf)
    assert missing.status_code == 422
    other = _cancel(client, order["order_number"], {"reason": "other"})
    assert other.status_code == 422

    cancelled = _cancel(client, order["order_number"])
    assert cancelled.status_code == 200, cancelled.text
    body = cancelled.json()
    assert body["status"] == "cancelled"
    assert body["cancellation_reason"] == "changed_mind"
    assert body["cancellation_comments"] == "Need a different size later."
    assert body["cancelled_at"]
    assert body["refund_status"] == "none"
    assert body["can_cancel"] is False
    assert body["payment_status"] == "failed"

    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        stored = db.query(Order).filter(Order.order_number == order["order_number"]).one()
        assert variant is not None
        assert variant.stock_quantity == 3
        assert variant.reserved_quantity == 0
        assert stored.cancellation_reason == "changed_mind"
        assert stored.cancelled_at is not None
    finally:
        db.close()


def test_paid_razorpay_cancellation_initiates_verified_refund(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    _, variant_m, address, _csrf_headers = _prepare_customer_bag(client, mailbox, stock_m=4)
    order = _place(client, address["id"], "paid-cancel")
    paid = _pay(client, razorpay_gateway, order)
    assert paid["cancel_refund_required"] is True
    assert paid["cancel_refund_amount_paise"] == order["total_paise"]

    cancelled = _cancel(client, order["order_number"], key="cancel-paid-1")
    assert cancelled.status_code == 200, cancelled.text
    body = cancelled.json()
    assert body["status"] == "cancelled"
    assert body["payment_status"] == "refunded"
    assert body["refund_status"] == "refunded"
    assert body["refunds"][0]["display_status"] == "refunded"
    assert body["cancellation_reason"] == "changed_mind"

    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 4
        assert variant.reserved_quantity == 0
        assert db.query(PaymentRefund).count() == 1
    finally:
        db.close()

    replay = _cancel(client, order["order_number"], key="cancel-paid-1")
    assert replay.status_code == 200
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 4
        assert db.query(PaymentRefund).count() == 1
    finally:
        db.close()


def test_pending_refund_is_not_shown_as_refunded_until_verified(
    client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway
) -> None:
    _, variant_m, address, _csrf_headers = _prepare_customer_bag(client, mailbox, stock_m=2)
    order = _place(client, address["id"], "pending-refund")
    _pay(client, razorpay_gateway, order)
    razorpay_gateway.refund_status = "pending"

    cancelled = _cancel(client, order["order_number"])
    assert cancelled.status_code == 200, cancelled.text
    body = cancelled.json()
    assert body["status"] == "cancelled"
    assert body["payment_status"] == "paid"
    assert body["refund_status"] == "processing"
    assert body["refunds"][0]["status"] == "pending"
    assert body["refunds"][0]["display_status"] == "processing"
    assert body["payment_status"] != "refunded"

    refund_id = body["refunds"][0]["razorpay_refund_id"]
    razorpay_gateway.refunds[refund_id]["status"] = "processed"
    refreshed = client.get(f"/api/v1/orders/{order['order_number']}")
    assert refreshed.status_code == 200
    assert refreshed.json()["refund_status"] == "refunded"
    assert refreshed.json()["payment_status"] == "refunded"

    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 2
    finally:
        db.close()


def test_refund_failure_does_not_cancel_paid_order(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    _, variant_m, address, _csrf_headers = _prepare_customer_bag(client, mailbox, stock_m=3)
    order = _place(client, address["id"], "refund-fail")
    _pay(client, razorpay_gateway, order)
    razorpay_gateway.fail_refunds = True

    failed = _cancel(client, order["order_number"])
    assert failed.status_code == 502
    assert failed.json()["error"]["code"] == "REFUND_FAILED"

    current = client.get(f"/api/v1/orders/{order['order_number']}")
    assert current.json()["status"] == "confirmed"
    assert current.json()["can_cancel"] is True
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        stored = db.query(Order).filter(Order.order_number == order["order_number"]).one()
        assert variant is not None
        assert variant.stock_quantity == 2
        assert stored.status == "confirmed"
        assert stored.cancelled_at is None
        assert db.query(PaymentRefund).count() == 0
    finally:
        db.close()


def test_development_paid_cancellation_restores_stock_without_claiming_razorpay_refund(client: TestClient, mailbox) -> None:
    _, variant_m, address, csrf = _prepare_customer_bag(client, mailbox, stock_m=2)
    order = _place(client, address["id"], "dev-paid-cancel")
    paid = client.post(f"/api/v1/dev/orders/{order['order_number']}/confirm-payment", headers=csrf)
    assert paid.status_code == 200
    assert paid.json()["cancel_refund_required"] is False

    cancelled = _cancel(client, order["order_number"], {"reason": "found_better_price"})
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled.json()["refunds"] == []
    assert cancelled.json()["refund_status"] == "none"
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 2
    finally:
        db.close()


def test_cancellation_auth_eligibility_and_admin_visibility(client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway) -> None:
    _, variant_m, address, _csrf_headers = _prepare_customer_bag(client, mailbox)
    order = _place(client, address["id"], "auth-cancel")
    _pay(client, razorpay_gateway, order)

    anonymous = TestClient(app)
    anonymous.get("/api/v1/auth/csrf")
    denied = anonymous.post(
        f"/api/v1/orders/{order['order_number']}/cancel",
        json=CANCEL_BODY,
        headers={"X-CSRF-Token": anonymous.cookies.get("urbancart_csrf")},
    )
    assert denied.status_code in {401, 403}

    _logout(client)
    _register_verified(client, mailbox, "mira@example.com", "Mira Shah")
    hidden = _cancel(client, order["order_number"])
    assert hidden.status_code == 404

    _logout(client)
    client.post("/api/v1/auth/login", json={"email": "asha@example.com", "password": "correcthorse"}, headers=_csrf(client))
    cancelled = _cancel(client, order["order_number"], {"reason": "delivery_too_slow", "comments": "Leaving town."})
    assert cancelled.status_code == 200

    _logout(client)
    admin = _login_admin(client)
    detail = client.get(f"/api/v1/admin/orders/{order['order_number']}")
    assert detail.status_code == 200
    assert detail.json()["cancellation_reason"] == "delivery_too_slow"
    assert detail.json()["cancellation_comments"] == "Leaving town."
    assert detail.json()["cancelled_at"]

    shipped_setup_logout = True
    assert shipped_setup_logout
    _logout(client)
    _register_verified(client, mailbox, "kabir@example.com", "Kabir Rao")
    kabir_address = client.post("/api/v1/users/me/addresses", json={**ADDRESS, "recipient_name": "Kabir Rao"}, headers=_csrf(client)).json()
    client.post("/api/v1/cart/items", json={"variant_id": variant_m["id"], "quantity": 1}, headers=_csrf(client))
    second = _place(client, kabir_address["id"], "ship-block")
    _pay(client, razorpay_gateway, second)
    _logout(client)
    admin = _login_admin(client)
    processing = client.patch(
        f"/api/v1/admin/orders/{second['order_number']}/fulfillment",
        json={"fulfillment_status": "processing"},
        headers=admin,
    )
    assert processing.status_code == 200, processing.text
    shipped = client.patch(
        f"/api/v1/admin/orders/{second['order_number']}/fulfillment",
        json={"fulfillment_status": "shipped", "courier_name": "Delhivery", "tracking_number": "UC123"},
        headers=_csrf(client),
    )
    assert shipped.status_code == 200, shipped.text
    _logout(client)
    client.post("/api/v1/auth/login", json={"email": "kabir@example.com", "password": "correcthorse"}, headers=_csrf(client))
    blocked = _cancel(client, second["order_number"])
    assert blocked.status_code == 400
    assert blocked.json()["error"]["code"] == "ORDER_NOT_CANCELLABLE"


def test_duplicate_concurrent_paid_cancellations_restore_stock_once(
    client: TestClient, mailbox, razorpay_gateway: FakeRazorpayGateway
) -> None:
    _, variant_m, address, _csrf_headers = _prepare_customer_bag(client, mailbox, stock_m=5)
    order = _place(client, address["id"], "dup-cancel")
    _pay(client, razorpay_gateway, order)
    cookies = dict(client.cookies)

    def cancel_once() -> int:
        local = TestClient(app)
        for name, value in cookies.items():
            local.cookies.set(name, value)
        response = local.post(
            f"/api/v1/orders/{order['order_number']}/cancel",
            json=CANCEL_BODY,
            headers={"X-CSRF-Token": cookies["urbancart_csrf"], "Idempotency-Key": "same-cancel"},
        )
        return response.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: cancel_once(), range(2)))
    assert results == [200, 200]
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 5
        assert db.query(PaymentRefund).count() == 1
        stored = db.query(Order).filter(Order.order_number == order["order_number"]).one()
        assert stored.status == "cancelled"
        assert stored.cancellation_reason == "changed_mind"
    finally:
        db.close()

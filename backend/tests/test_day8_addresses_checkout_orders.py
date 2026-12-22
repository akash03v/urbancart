import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.email import MemoryEmailSender
from app.main import app
from app.modules.auth.service import create_admin_user
from app.modules.catalog.models import Product, ProductVariant
from app.modules.coupons.models import Coupon
from app.modules.orders.models import Order
from app.modules.users.models import User

ADMIN_EMAIL = "owner@example.com"
ADMIN_PASSWORD = "admin-password"
ADDRESS = {
    "label": "home",
    "recipient_name": "Asha Mehta",
    "phone": "9876543210",
    "line1": "12 Linking Road",
    "line2": "Bandra West",
    "landmark": "Near the bakery",
    "city": "Mumbai",
    "state": "Maharashtra",
    "postal_code": "400050",
    "country": "IN",
}


def _csrf(client: TestClient) -> dict[str, str]:
    if not client.cookies.get("urbancart_csrf"):
        client.get("/api/v1/auth/csrf")
    return {"X-CSRF-Token": client.cookies.get("urbancart_csrf")}


def _otp(mailbox: MemoryEmailSender) -> str:
    assert mailbox.last_message is not None
    match = re.search(r"\b(\d{6})\b", mailbox.last_message.text)
    assert match is not None
    return match.group(1)


def _create_admin() -> None:
    db: Session = SessionLocal()
    try:
        create_admin_user(db, email=ADMIN_EMAIL, password=ADMIN_PASSWORD, full_name="UrbanCart Owner")
    finally:
        db.close()


def _login_admin(client: TestClient) -> dict[str, str]:
    db: Session = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == ADMIN_EMAIL).first()
    finally:
        db.close()
    if existing is None:
        _create_admin()
    response = client.post(
        "/api/v1/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        headers=_csrf(client),
    )
    assert response.status_code == 200
    return _csrf(client)


def _register_verified(client: TestClient, mailbox: MemoryEmailSender, email: str, name: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correcthorse", "full_name": name},
        headers=_csrf(client),
    )
    assert response.status_code == 201, response.text
    verified = client.post("/api/v1/auth/email/verify", json={"code": _otp(mailbox)}, headers=_csrf(client))
    assert verified.status_code == 200, verified.text
    return _csrf(client)


def _logout(client: TestClient) -> None:
    response = client.post("/api/v1/auth/logout", headers=_csrf(client))
    assert response.status_code == 204


def _create_published_product(client: TestClient, csrf: dict[str, str], *, stock_m: int = 4, price: int = 199900):
    category = client.post(
        "/api/v1/admin/categories",
        json={
            "name": "Studio Shirts",
            "slug": f"studio-shirts-{uuid4().hex[:8]}",
            "description": "Everyday shirts",
            "parent_id": None,
            "is_active": True,
            "sort_order": 1,
            "size_system": "clothing",
        },
        headers=csrf,
    )
    assert category.status_code == 201, category.text
    product = client.post(
        "/api/v1/admin/products",
        json={
            "name": "Studio Oxford Shirt",
            "slug": f"studio-oxford-shirt-{uuid4().hex[:8]}",
            "description": "A crisp oxford shirt for everyday wear.",
            "brand": "Studio",
            "category_id": category.json()["id"],
            "status": "active",
            "is_featured": True,
            "is_new_arrival": True,
            "style": "shirt",
            "color": "White",
            "color_hex": "#F5F5F0",
            "regular_price_paise": 249900,
            "sale_price_paise": price,
            "variants": [
                {"size": "S", "sku": f"STUDIOOX-WHI-S-{uuid4().hex[:6].upper()}", "stock_quantity": 2},
                {"size": "M", "sku": f"STUDIOOX-WHI-M-{uuid4().hex[:6].upper()}", "stock_quantity": stock_m},
            ],
        },
        headers=csrf,
    )
    assert product.status_code == 201, product.text
    return product.json()


def _coupon_payload(**overrides):
    now = datetime.now(UTC)
    payload = {
        "code": "welcome10",
        "description": "Welcome offer",
        "discount_type": "percent",
        "percent_off": 10,
        "amount_off_paise": None,
        "max_discount_paise": 20000,
        "min_order_paise": 100000,
        "starts_at": (now - timedelta(days=1)).isoformat(),
        "ends_at": (now + timedelta(days=7)).isoformat(),
        "usage_limit": 1,
        "per_user_limit": 1,
        "is_active": True,
    }
    payload.update(overrides)
    return payload


def _prepare_customer_bag(client: TestClient, mailbox: MemoryEmailSender, *, stock_m: int = 4, quantity: int = 1, price: int = 199900):
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf, stock_m=stock_m, price=price)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    _logout(client)
    csrf = _register_verified(client, mailbox, "asha@example.com", "Asha Mehta")
    address = client.post("/api/v1/users/me/addresses", json=ADDRESS, headers=csrf)
    assert address.status_code == 201, address.text
    added = client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_m["id"], "quantity": quantity},
        headers=_csrf(client),
    )
    assert added.status_code == 200, added.text
    return product, variant_m, address.json(), _csrf(client)


def test_address_validation_default_and_ownership(client: TestClient, mailbox: MemoryEmailSender) -> None:
    csrf = _register_verified(client, mailbox, "asha@example.com", "Asha Mehta")
    invalid_pin = client.post("/api/v1/users/me/addresses", json={**ADDRESS, "postal_code": "012345"}, headers=csrf)
    assert invalid_pin.status_code == 422
    invalid_phone = client.post("/api/v1/users/me/addresses", json={**ADDRESS, "phone": "12345"}, headers=csrf)
    assert invalid_phone.status_code == 422
    short_line = client.post("/api/v1/users/me/addresses", json={**ADDRESS, "line1": "pu"}, headers=csrf)
    assert short_line.status_code == 422
    assert short_line.json()["error"]["details"][0]["field"] == "body.line1"

    formatted = client.post(
        "/api/v1/users/me/addresses",
        json={
            **ADDRESS,
            "recipient_name": "  akash harkar  ",
            "phone": "+91 89991 52842",
            "postal_code": "414 202",
            "line1": "  12 Main Road  ",
            "city": "Pune",
            "state": "Maharashtra",
        },
        headers=csrf,
    )
    assert formatted.status_code == 201, formatted.text
    assert formatted.json()["phone"] == "8999152842"
    assert formatted.json()["postal_code"] == "414202"
    assert formatted.json()["recipient_name"] == "akash harkar"
    assert formatted.json()["line1"] == "12 Main Road"

    created = client.post("/api/v1/users/me/addresses", json=ADDRESS, headers=csrf)
    assert created.status_code == 201, created.text
    assert formatted.json()["is_default"] is True
    assert created.json()["is_default"] is False
    assert created.json()["phone"] == "9876543210"

    work = client.post(
        "/api/v1/users/me/addresses",
        json={**ADDRESS, "label": "work", "line1": "88 Office Park", "is_default": True},
        headers=csrf,
    )
    assert work.status_code == 201
    listed = client.get("/api/v1/users/me/addresses")
    defaults = [item for item in listed.json()["items"] if item["is_default"]]
    assert len(defaults) == 1
    assert defaults[0]["id"] == work.json()["id"]

    edited = client.patch(
        f"/api/v1/users/me/addresses/{created.json()['id']}",
        json={"landmark": "Opposite the metro"},
        headers=_csrf(client),
    )
    assert edited.status_code == 200
    assert edited.json()["landmark"] == "Opposite the metro"

    address_id = created.json()["id"]
    _logout(client)
    other = _register_verified(client, mailbox, "mira@example.com", "Mira Shah")
    stolen = client.patch(f"/api/v1/users/me/addresses/{address_id}", json={"city": "Pune"}, headers=other)
    assert stolen.status_code == 404
    missing = client.delete(f"/api/v1/users/me/addresses/{address_id}", headers=other)
    assert missing.status_code == 404


def test_checkout_requires_verified_customer_and_ignores_client_totals(client: TestClient, mailbox: MemoryEmailSender) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf, price=199900)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    _logout(client)

    guest = client.post("/api/v1/checkout", json={"address_id": str(uuid4())}, headers=_csrf(client))
    assert guest.status_code == 401

    registered = client.post(
        "/api/v1/auth/register",
        json={"email": "new@example.com", "password": "correcthorse", "full_name": "New User"},
        headers=_csrf(client),
    )
    assert registered.status_code == 201
    unverified = client.get("/api/v1/checkout/preview")
    assert unverified.status_code == 403
    _logout(client)

    product, variant_m, address, csrf = _prepare_customer_bag(client, mailbox, price=199900)
    preview = client.get("/api/v1/checkout/preview")
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["subtotal_paise"] == 199900
    assert body["shipping_paise"] == 9900
    assert body["total_paise"] == 209800
    assert body["razorpay_ready"] is False
    assert body["dev_payment_available"] is True

    stale_total = client.post(
        "/api/v1/checkout",
        json={"address_id": address["id"], "expected_total_paise": 1, "total_paise": 1},
        headers={**csrf, "Idempotency-Key": "price-check"},
    )
    assert stale_total.status_code == 409
    assert stale_total.json()["error"]["code"] == "PRICE_CHANGED"

    placed = client.post(
        "/api/v1/checkout",
        json={"address_id": address["id"], "expected_total_paise": body["total_paise"]},
        headers={**csrf, "Idempotency-Key": "order-once"},
    )
    assert placed.status_code == 201, placed.text
    order = placed.json()
    assert order["status"] == "pending_payment"
    assert order["payment_status"] == "pending"
    assert order["total_paise"] == 209800
    assert order["items"][0]["unit_price_paise"] == 199900
    assert order["shipping_address"]["postal_code"] == "400050"
    assert order["is_test"] is False

    replay = client.post(
        "/api/v1/checkout",
        json={"address_id": address["id"]},
        headers={**_csrf(client), "Idempotency-Key": "order-once"},
    )
    assert replay.status_code == 201
    assert replay.json()["order_number"] == order["order_number"]

    empty = client.post(
        "/api/v1/checkout",
        json={"address_id": address["id"]},
        headers={**_csrf(client), "Idempotency-Key": "second-order"},
    )
    assert empty.status_code == 400
    assert empty.json()["error"]["code"] == "CART_EMPTY"

    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 4
        assert variant.reserved_quantity == 1
    finally:
        db.close()


def test_dev_payment_captures_stock_and_blocks_admin_fake_payment(client: TestClient, mailbox: MemoryEmailSender) -> None:
    product, variant_m, address, csrf = _prepare_customer_bag(client, mailbox)
    placed = client.post(
        "/api/v1/checkout",
        json={"address_id": address["id"]},
        headers={**csrf, "Idempotency-Key": "pay-dev"},
    )
    assert placed.status_code == 201, placed.text
    order_number = placed.json()["order_number"]

    paid = client.post(f"/api/v1/dev/orders/{order_number}/confirm-payment", headers=_csrf(client))
    assert paid.status_code == 200, paid.text
    assert paid.json()["status"] == "confirmed"
    assert paid.json()["payment_status"] == "paid"
    assert paid.json()["is_test"] is True
    again = client.post(f"/api/v1/dev/orders/{order_number}/confirm-payment", headers=_csrf(client))
    assert again.status_code == 200
    assert again.json()["payment_status"] == "paid"

    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 3
        assert variant.reserved_quantity == 0
        stored = db.query(Product).filter(Product.id == product["id"]).one()
        stored_item_price = paid.json()["items"][0]["unit_price_paise"]
        variant.price_paise = 111
        stored.name = "Renamed Shirt"
        db.commit()
    finally:
        db.close()

    historic = client.get(f"/api/v1/orders/{order_number}")
    assert historic.status_code == 200
    assert historic.json()["items"][0]["unit_price_paise"] == stored_item_price
    assert historic.json()["items"][0]["product_name"] == "Studio Oxford Shirt"

    _logout(client)
    admin_csrf = _login_admin(client)
    fake = client.patch(
        f"/api/v1/admin/orders/{order_number}/fulfillment",
        json={"fulfillment_status": "processing", "payment_status": "paid"},
        headers=admin_csrf,
    )
    assert fake.status_code == 200
    assert fake.json()["payment_status"] == "paid"
    processing = client.patch(
        f"/api/v1/admin/orders/{order_number}/fulfillment",
        json={"fulfillment_status": "processing"},
        headers=_csrf(client),
    )
    assert processing.status_code == 200
    shipped = client.patch(
        f"/api/v1/admin/orders/{order_number}/fulfillment",
        json={"fulfillment_status": "shipped", "courier_name": "Delhivery", "tracking_number": "DL123"},
        headers=_csrf(client),
    )
    assert shipped.status_code == 200
    assert shipped.json()["courier_name"] == "Delhivery"
    illegal = client.patch(
        f"/api/v1/admin/orders/{order_number}/fulfillment",
        json={"fulfillment_status": "processing"},
        headers=_csrf(client),
    )
    assert illegal.status_code == 400
    dashboard = client.get("/api/v1/admin/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["paid_revenue_paise"] == 0
    assert dashboard.json()["paid_order_count"] == 0
    assert dashboard.json()["test_paid_revenue_paise"] == paid.json()["total_paise"]
    assert dashboard.json()["pending_payment_count"] == 0


def test_customer_cannot_read_another_order_and_can_cancel_before_ship(client: TestClient, mailbox: MemoryEmailSender) -> None:
    _, _, address, csrf = _prepare_customer_bag(client, mailbox)
    placed = client.post("/api/v1/checkout", json={"address_id": address["id"]}, headers={**csrf, "Idempotency-Key": "cancel-me"})
    order_number = placed.json()["order_number"]
    cancelled = client.post(
        f"/api/v1/orders/{order_number}/cancel",
        json={"reason": "changed_mind"},
        headers=_csrf(client),
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    _logout(client)
    _register_verified(client, mailbox, "mira@example.com", "Mira Shah")
    hidden = client.get(f"/api/v1/orders/{order_number}")
    assert hidden.status_code == 404
    listed = client.get("/api/v1/orders")
    assert listed.status_code == 200
    assert listed.json()["total"] == 0


def test_coupon_limits_are_reserved_and_released(client: TestClient, mailbox: MemoryEmailSender) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf, stock_m=3, price=199900)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    coupon = client.post("/api/v1/admin/coupons", json=_coupon_payload(), headers=csrf)
    assert coupon.status_code == 201, coupon.text
    _logout(client)

    csrf = _register_verified(client, mailbox, "asha@example.com", "Asha Mehta")
    address = client.post("/api/v1/users/me/addresses", json=ADDRESS, headers=csrf).json()
    client.post("/api/v1/cart/items", json={"variant_id": variant_m["id"], "quantity": 1}, headers=_csrf(client))
    applied = client.post("/api/v1/cart/coupon", json={"code": "WELCOME10"}, headers=_csrf(client))
    assert applied.status_code == 200, applied.text
    placed = client.post("/api/v1/checkout", json={"address_id": address["id"]}, headers={**_csrf(client), "Idempotency-Key": "coupon-1"})
    assert placed.status_code == 201, placed.text
    assert placed.json()["discount_paise"] == 19990

    db = SessionLocal()
    try:
        stored = db.get(Coupon, coupon.json()["id"])
        assert stored is not None
        assert stored.times_used == 0
    finally:
        db.close()

    _logout(client)
    csrf = _register_verified(client, mailbox, "mira@example.com", "Mira Shah")
    other_address = client.post("/api/v1/users/me/addresses", json={**ADDRESS, "recipient_name": "Mira Shah"}, headers=csrf).json()
    client.post("/api/v1/cart/items", json={"variant_id": variant_m["id"], "quantity": 1}, headers=_csrf(client))
    blocked = client.post("/api/v1/cart/coupon", json={"code": "WELCOME10"}, headers=_csrf(client))
    assert blocked.status_code == 400
    assert blocked.json()["error"]["code"] == "COUPON_USAGE_LIMIT"

    _logout(client)
    client.post("/api/v1/auth/login", json={"email": "asha@example.com", "password": "correcthorse"}, headers=_csrf(client))
    cancelled = client.post(
        f"/api/v1/orders/{placed.json()['order_number']}/cancel",
        json={"reason": "ordered_by_mistake"},
        headers=_csrf(client),
    )
    assert cancelled.status_code == 200

    _logout(client)
    client.post("/api/v1/auth/login", json={"email": "mira@example.com", "password": "correcthorse"}, headers=_csrf(client))
    reused = client.post("/api/v1/cart/coupon", json={"code": "WELCOME10"}, headers=_csrf(client))
    assert reused.status_code == 200, reused.text
    second = client.post(
        "/api/v1/checkout",
        json={"address_id": other_address["id"]},
        headers={**_csrf(client), "Idempotency-Key": "coupon-2"},
    )
    assert second.status_code == 201, second.text
    paid = client.post(f"/api/v1/dev/orders/{second.json()['order_number']}/confirm-payment", headers=_csrf(client))
    assert paid.status_code == 200
    db = SessionLocal()
    try:
        stored = db.get(Coupon, coupon.json()["id"])
        assert stored is not None
        assert stored.times_used == 1
    finally:
        db.close()


def test_concurrent_checkout_does_not_oversell(client: TestClient, mailbox: MemoryEmailSender) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf, stock_m=1, price=199900)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    _logout(client)

    def prepare(email: str, name: str) -> tuple[str, dict[str, str]]:
        local = TestClient(app)
        local.get("/api/v1/auth/csrf")
        headers = _register_verified(local, mailbox, email, name)
        address = local.post("/api/v1/users/me/addresses", json={**ADDRESS, "recipient_name": name}, headers=headers)
        added = local.post("/api/v1/cart/items", json={"variant_id": variant_m["id"], "quantity": 1}, headers=_csrf(local))
        assert added.status_code == 200, added.text
        cookies = {cookie.name: cookie.value for cookie in local.cookies.jar}
        return address.json()["id"], cookies

    first_address, first_cookies = prepare("one@example.com", "One Buyer")
    second_address, second_cookies = prepare("two@example.com", "Two Buyer")

    def place(address_id: str, cookies: dict[str, str], key: str) -> int:
        local = TestClient(app)
        for name, value in cookies.items():
            local.cookies.set(name, value)
        response = local.post(
            "/api/v1/checkout",
            json={"address_id": address_id},
            headers={"X-CSRF-Token": cookies["urbancart_csrf"], "Idempotency-Key": key},
        )
        return response.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda args: place(*args), [(first_address, first_cookies, "c1"), (second_address, second_cookies, "c2")]))

    assert sorted(results) == [201, 400]
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.reserved_quantity == 1
        assert variant.stock_quantity == 1
        assert db.query(Order).count() == 1
    finally:
        db.close()


def test_expired_reservation_releases_stock(client: TestClient, mailbox: MemoryEmailSender) -> None:
    _, variant_m, address, csrf = _prepare_customer_bag(client, mailbox, stock_m=1)
    placed = client.post("/api/v1/checkout", json={"address_id": address["id"]}, headers={**csrf, "Idempotency-Key": "expire"})
    assert placed.status_code == 201
    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.order_number == placed.json()["order_number"]).one()
        order.reservation_expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()
    finally:
        db.close()

    listed = client.get("/api/v1/orders")
    assert listed.status_code == 200
    assert listed.json()["items"][0]["status"] == "cancelled"
    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.reserved_quantity == 0
        assert variant.stock_quantity == 1
    finally:
        db.close()


def test_admin_order_search_and_customer_forbidden(client: TestClient, mailbox: MemoryEmailSender) -> None:
    _, _, address, csrf = _prepare_customer_bag(client, mailbox)
    placed = client.post("/api/v1/checkout", json={"address_id": address["id"]}, headers={**csrf, "Idempotency-Key": "admin-list"})
    assert placed.status_code == 201
    forbidden = client.get("/api/v1/admin/orders")
    assert forbidden.status_code == 403
    _logout(client)
    admin_csrf = _login_admin(client)
    listed = client.get("/api/v1/admin/orders", params={"q": "asha", "status": "pending_payment", "sort": "newest"})
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] == 1
    detail = client.get(f"/api/v1/admin/orders/{placed.json()['order_number']}")
    assert detail.status_code == 200
    pending_paid = client.patch(
        f"/api/v1/admin/orders/{placed.json()['order_number']}/fulfillment",
        json={"fulfillment_status": "processing"},
        headers=admin_csrf,
    )
    assert pending_paid.status_code == 400
    settings = client.patch(
        "/api/v1/admin/store/settings",
        json={"shipping_fee_paise": 4900, "free_shipping_threshold_paise": 150000},
        headers=_csrf(client),
    )
    assert settings.status_code == 200
    assert settings.json()["shipping_fee_paise"] == 4900


def test_production_refuses_development_payment(client: TestClient, mailbox: MemoryEmailSender, monkeypatch: pytest.MonkeyPatch) -> None:
    _, _, address, csrf = _prepare_customer_bag(client, mailbox)
    placed = client.post("/api/v1/checkout", json={"address_id": address["id"]}, headers={**csrf, "Idempotency-Key": "prod-pay"})
    assert placed.status_code == 201

    class ProductionSettings:
        is_production = True

    monkeypatch.setattr("app.modules.orders.service.get_settings", lambda: ProductionSettings())
    refused = client.post(
        f"/api/v1/dev/orders/{placed.json()['order_number']}/confirm-payment",
        headers=_csrf(client),
    )
    assert refused.status_code == 404
    still_pending = client.get(f"/api/v1/orders/{placed.json()['order_number']}")
    assert still_pending.status_code == 200
    assert still_pending.json()["payment_status"] == "pending"
    assert still_pending.json()["is_test"] is False

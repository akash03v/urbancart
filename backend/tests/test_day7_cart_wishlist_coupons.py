from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.modules.auth.service import create_admin_user
from app.modules.catalog.models import ProductVariant
from app.modules.users.models import User

ADMIN_EMAIL = "owner@example.com"
ADMIN_PASSWORD = "admin-password"


def _csrf(client: TestClient) -> dict[str, str]:
    if not client.cookies.get("urbancart_csrf"):
        client.get("/api/v1/auth/csrf")
    return {"X-CSRF-Token": client.cookies.get("urbancart_csrf")}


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


def _register_customer(client: TestClient, email: str, name: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correcthorse", "full_name": name},
        headers=_csrf(client),
    )
    assert response.status_code == 201
    return _csrf(client)


def _create_published_product(client: TestClient, csrf: dict[str, str], *, stock_s: int = 4, stock_m: int = 8, price: int = 199900):
    category = client.post(
        "/api/v1/admin/categories",
        json={
            "name": "Studio Shirts",
            "slug": "studio-shirts",
            "description": "Everyday shirts",
            "parent_id": None,
            "is_active": True,
            "sort_order": 1,
            "size_system": "clothing",
        },
        headers=csrf,
    )
    assert category.status_code == 201
    product = client.post(
        "/api/v1/admin/products",
        json={
            "name": "Studio Oxford Shirt",
            "slug": "studio-oxford-shirt",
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
                {"size": "S", "sku": "STUDIOOX-WHI-S", "stock_quantity": stock_s},
                {"size": "M", "sku": "STUDIOOX-WHI-M", "stock_quantity": stock_m},
            ],
        },
        headers=csrf,
    )
    assert product.status_code == 201, product.text
    return product.json()


def _logout(client: TestClient) -> None:
    response = client.post("/api/v1/auth/logout", headers=_csrf(client))
    assert response.status_code == 204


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
        "usage_limit": 5,
        "per_user_limit": 1,
        "is_active": True,
    }
    payload.update(overrides)
    return payload


def test_guest_cart_uses_backend_prices_and_does_not_deduct_stock(client: TestClient) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    _logout(client)

    added = client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_m["id"], "quantity": 2, "unit_price_paise": 1},
        headers=_csrf(client),
    )
    assert added.status_code == 200, added.text
    body = added.json()
    assert body["item_count"] == 2
    assert body["items"][0]["unit_price_paise"] == 199900
    assert body["subtotal_paise"] == 399800
    assert body["items"][0]["sku"] == "STUDIOOX-WHI-M"
    assert client.cookies.get("urbancart_guest")

    db = SessionLocal()
    try:
        variant = db.get(ProductVariant, variant_m["id"])
        assert variant is not None
        assert variant.stock_quantity == 8
    finally:
        db.close()


def test_cart_rejects_quantity_above_stock(client: TestClient) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf, stock_m=2)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    _logout(client)

    too_many = client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_m["id"], "quantity": 3},
        headers=_csrf(client),
    )
    assert too_many.status_code == 400
    assert too_many.json()["error"]["code"] == "INSUFFICIENT_STOCK"

    added = client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_m["id"], "quantity": 2},
        headers=_csrf(client),
    )
    assert added.status_code == 200
    again = client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_m["id"], "quantity": 1},
        headers=_csrf(client),
    )
    assert again.status_code == 400


def test_guest_cart_merges_on_login_and_caps_stock(client: TestClient, csrf_headers: dict[str, str]) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf, stock_m=3)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    variant_s = next(item for item in product["variants"] if item["size"] == "S")
    _logout(client)

    _register_customer(client, "asha@example.com", "Asha Mehta")
    user_add = client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_m["id"], "quantity": 2},
        headers=_csrf(client),
    )
    assert user_add.status_code == 200
    _logout(client)

    guest_add = client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_m["id"], "quantity": 2},
        headers=_csrf(client),
    )
    assert guest_add.status_code == 200
    guest_s = client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_s["id"], "quantity": 1},
        headers=_csrf(client),
    )
    assert guest_s.status_code == 200

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "correcthorse"},
        headers=_csrf(client),
    )
    assert login.status_code == 200
    cart = client.get("/api/v1/cart")
    assert cart.status_code == 200
    lines = {item["sku"]: item["quantity"] for item in cart.json()["items"]}
    assert lines["STUDIOOX-WHI-M"] == 3
    assert lines["STUDIOOX-WHI-S"] == 1
    assert client.cookies.get("urbancart_guest") is None


def test_customer_cannot_change_another_customers_cart_item(client: TestClient) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    _logout(client)

    _register_customer(client, "asha@example.com", "Asha Mehta")
    added = client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_m["id"], "quantity": 1},
        headers=_csrf(client),
    )
    item_id = added.json()["items"][0]["id"]
    _logout(client)

    _register_customer(client, "neha@example.com", "Neha Shah")
    stolen = client.patch(
        f"/api/v1/cart/items/{item_id}",
        json={"quantity": 2},
        headers=_csrf(client),
    )
    assert stolen.status_code == 404
    other_cart = client.get("/api/v1/cart")
    assert other_cart.json()["items"] == []


def test_wishlist_prevents_duplicates_and_moves_to_cart(client: TestClient) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    _logout(client)
    _register_customer(client, "asha@example.com", "Asha Mehta")

    first = client.post("/api/v1/wishlist/items", json={"product_id": product["id"]}, headers=_csrf(client))
    assert first.status_code == 200
    second = client.post("/api/v1/wishlist/items", json={"product_id": product["id"]}, headers=_csrf(client))
    assert second.status_code == 200
    assert second.json()["item_count"] == 1

    moved = client.post(
        f"/api/v1/wishlist/items/{product['id']}/move-to-cart",
        json={"variant_id": variant_m["id"], "quantity": 1},
        headers=_csrf(client),
    )
    assert moved.status_code == 200
    assert moved.json()["item_count"] == 1
    wishlist = client.get("/api/v1/wishlist")
    assert wishlist.json()["item_count"] == 0


def test_coupon_validation_and_admin_permissions(client: TestClient) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    created = client.post("/api/v1/admin/coupons", json=_coupon_payload(), headers=csrf)
    assert created.status_code == 201, created.text
    coupon_id = created.json()["id"]
    assert created.json()["code"] == "WELCOME10"

    expired = client.post(
        "/api/v1/admin/coupons",
        json=_coupon_payload(
            code="OLD10",
            starts_at=(datetime.now(UTC) - timedelta(days=10)).isoformat(),
            ends_at=(datetime.now(UTC) - timedelta(days=1)).isoformat(),
        ),
        headers=csrf,
    )
    assert expired.status_code == 201
    _logout(client)

    _register_customer(client, "asha@example.com", "Asha Mehta")
    denied = client.post("/api/v1/admin/coupons", json=_coupon_payload(code="NOPE10"), headers=_csrf(client))
    assert denied.status_code == 403

    client.post("/api/v1/cart/items", json={"variant_id": variant_m["id"], "quantity": 1}, headers=_csrf(client))
    preview = client.post("/api/v1/coupons/validate", json={"code": "welcome10"}, headers=_csrf(client))
    assert preview.status_code == 200, preview.text
    assert preview.json()["discount_paise"] == 19990
    assert preview.json()["total_paise"] == 179910

    applied = client.post("/api/v1/cart/coupon", json={"code": "WELCOME10"}, headers=_csrf(client))
    assert applied.status_code == 200
    assert applied.json()["discount_paise"] == 19990
    assert applied.json()["coupon"]["code"] == "WELCOME10"

    invalid = client.post("/api/v1/cart/coupon", json={"code": "MISSING"}, headers=_csrf(client))
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "COUPON_INVALID"

    expired_apply = client.post("/api/v1/coupons/validate", json={"code": "OLD10"}, headers=_csrf(client))
    assert expired_apply.status_code == 400
    assert expired_apply.json()["error"]["code"] == "COUPON_EXPIRED"

    removed = client.delete("/api/v1/cart/coupon", headers=_csrf(client))
    assert removed.status_code == 200
    assert removed.json()["coupon"] is None
    assert removed.json()["discount_paise"] == 0

    _logout(client)
    csrf = _login_admin(client)
    deactivated = client.patch(f"/api/v1/admin/coupons/{coupon_id}", json={"is_active": False}, headers=csrf)
    assert deactivated.status_code == 200
    assert deactivated.json()["is_active"] is False
    _logout(client)

    client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "correcthorse"},
        headers=_csrf(client),
    )
    inactive = client.post("/api/v1/coupons/validate", json={"code": "WELCOME10"}, headers=_csrf(client))
    assert inactive.status_code == 400
    assert inactive.json()["error"]["code"] == "COUPON_INVALID"


def test_fixed_coupon_cannot_exceed_subtotal_and_min_order(client: TestClient) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf, price=50000)
    variant_s = next(item for item in product["variants"] if item["size"] == "S")
    created = client.post(
        "/api/v1/admin/coupons",
        json=_coupon_payload(
            code="FLAT100",
            discount_type="fixed_paise",
            percent_off=None,
            amount_off_paise=10000,
            max_discount_paise=None,
            min_order_paise=80000,
        ),
        headers=csrf,
    )
    assert created.status_code == 201, created.text
    _logout(client)

    client.post("/api/v1/cart/items", json={"variant_id": variant_s["id"], "quantity": 1}, headers=_csrf(client))
    too_small = client.post("/api/v1/coupons/validate", json={"code": "FLAT100"}, headers=_csrf(client))
    assert too_small.status_code == 400
    assert too_small.json()["error"]["code"] == "COUPON_MIN_ORDER"

    client.post("/api/v1/cart/items", json={"variant_id": variant_s["id"], "quantity": 1}, headers=_csrf(client))
    preview = client.post("/api/v1/coupons/validate", json={"code": "FLAT100"}, headers=_csrf(client))
    assert preview.status_code == 200
    assert preview.json()["subtotal_paise"] == 100000
    assert preview.json()["discount_paise"] == 10000


def test_coupon_usage_limit_is_enforced(client: TestClient) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    created = client.post(
        "/api/v1/admin/coupons",
        json=_coupon_payload(code="LIMIT1", usage_limit=1, min_order_paise=0),
        headers=csrf,
    )
    assert created.status_code == 201, created.text
    coupon_id = created.json()["id"]
    _logout(client)

    db = SessionLocal()
    try:
        from app.modules.coupons.models import Coupon

        coupon = db.get(Coupon, coupon_id)
        assert coupon is not None
        coupon.times_used = 1
        db.commit()
    finally:
        db.close()

    client.post("/api/v1/cart/items", json={"variant_id": variant_m["id"], "quantity": 1}, headers=_csrf(client))
    limited = client.post("/api/v1/coupons/validate", json={"code": "LIMIT1"}, headers=_csrf(client))
    assert limited.status_code == 400
    assert limited.json()["error"]["code"] == "COUPON_USAGE_LIMIT"


def test_unauthenticated_admin_coupon_list_is_denied(client: TestClient) -> None:
    response = client.get("/api/v1/admin/coupons")
    assert response.status_code == 401


def test_cart_update_and_remove(client: TestClient) -> None:
    csrf = _login_admin(client)
    product = _create_published_product(client, csrf)
    variant_m = next(item for item in product["variants"] if item["size"] == "M")
    _logout(client)

    added = client.post(
        "/api/v1/cart/items",
        json={"variant_id": variant_m["id"], "quantity": 1},
        headers=_csrf(client),
    )
    item_id = added.json()["items"][0]["id"]
    updated = client.patch(f"/api/v1/cart/items/{item_id}", json={"quantity": 3}, headers=_csrf(client))
    assert updated.status_code == 200
    assert updated.json()["items"][0]["quantity"] == 3
    removed = client.delete(f"/api/v1/cart/items/{item_id}", headers=_csrf(client))
    assert removed.status_code == 200
    assert removed.json()["items"] == []


def test_missing_variant_and_unknown_item(client: TestClient) -> None:
    missing = client.post(
        "/api/v1/cart/items",
        json={"variant_id": str(uuid4()), "quantity": 1},
        headers=_csrf(client),
    )
    assert missing.status_code == 404

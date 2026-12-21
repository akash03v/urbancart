from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.modules.auth.service import create_admin_user
from app.modules.inventory.service import set_variant_stock
from app.modules.users.models import User

ADMIN_EMAIL = "owner@example.com"
ADMIN_PASSWORD = "admin-password"


def _create_admin() -> None:
    db: Session = SessionLocal()
    try:
        create_admin_user(db, email=ADMIN_EMAIL, password=ADMIN_PASSWORD, full_name="UrbanCart Owner")
    finally:
        db.close()


def _csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies.get("urbancart_csrf")}


def _login_admin(client: TestClient, csrf_headers: dict[str, str]) -> dict[str, str]:
    _create_admin()
    response = client.post(
        "/api/v1/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        headers=csrf_headers,
    )
    assert response.status_code == 200
    return _csrf(client)


def _register_customer(client: TestClient, csrf_headers: dict[str, str], mailbox) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "asha@example.com", "password": "correcthorse", "full_name": "Asha Mehta"},
        headers=csrf_headers,
    )
    assert response.status_code == 201
    csrf = {"X-CSRF-Token": client.cookies.get("urbancart_csrf")}
    import re

    match = re.search(r"\b(\d{6})\b", mailbox.last_message.text)
    assert match is not None
    verify = client.post("/api/v1/auth/email/verify", json={"code": match.group(1)}, headers=csrf)
    assert verify.status_code == 200


def _category_payload(**overrides):
    payload = {
        "name": "Studio Shirts",
        "slug": "studio-shirts",
        "description": "Everyday shirts",
        "parent_id": None,
        "is_active": True,
        "sort_order": 1,
        "size_system": "clothing",
    }
    payload.update(overrides)
    return payload


def _product_payload(category_id: str, **overrides):
    payload = {
        "name": "Studio Oxford Shirt",
        "slug": "studio-oxford-shirt",
        "description": "A crisp oxford shirt for everyday wear.",
        "brand": "Studio",
        "category_id": category_id,
        "status": "draft",
        "is_featured": True,
        "is_new_arrival": True,
        "style": "shirt",
        "color": "White",
        "color_hex": "#F5F5F0",
        "regular_price_paise": 249900,
        "sale_price_paise": 199900,
        "variants": [
            {"size": "S", "sku": "STUDIOOX-WHI-S", "stock_quantity": 4},
            {"size": "M", "sku": "STUDIOOX-WHI-M", "stock_quantity": 8},
        ],
    }
    payload.update(overrides)
    return payload


FORBIDDEN_CUSTOMER_FIELDS = {
    "password_hash",
    "password",
    "provider_subject",
    "otp",
    "otp_hash",
    "token_hash",
    "refresh_token",
    "csrf_token",
}


def _create_catalogue(client: TestClient, csrf_headers: dict[str, str]) -> dict:
    category_id = client.post("/api/v1/admin/categories", json=_category_payload(), headers=csrf_headers).json()["id"]
    product = client.post("/api/v1/admin/products", json=_product_payload(category_id, status="active"), headers=csrf_headers)
    assert product.status_code == 201
    return product.json()


def test_unauthenticated_day6_admin_apis_are_denied(client: TestClient) -> None:
    for path in (
        "/api/v1/admin/inventory",
        "/api/v1/admin/inventory/summary",
        "/api/v1/admin/inventory/movements",
        "/api/v1/admin/customers",
        f"/api/v1/admin/customers/{uuid4()}",
    ):
        response = client.get(path)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_customer_cannot_use_inventory_or_customer_admin_apis(
    client: TestClient, csrf_headers: dict[str, str], mailbox
) -> None:
    _register_customer(client, csrf_headers, mailbox)
    me = client.get("/api/v1/users/me")
    assert me.status_code == 200
    customer_id = me.json()["id"]
    assert client.get("/api/v1/admin/customers").status_code == 403
    other_customer = client.get(f"/api/v1/admin/customers/{customer_id}")
    assert other_customer.status_code == 403
    assert other_customer.json()["error"]["code"] == "FORBIDDEN"
    assert client.get("/api/v1/admin/inventory/summary").status_code == 403
    denied = client.post(
        f"/api/v1/admin/inventory/variants/{uuid4()}/adjust",
        json={"stock_quantity": 3, "reason": "correction"},
        headers=_csrf(client),
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "FORBIDDEN"
    profile = client.get("/api/v1/users/me").json()
    assert "password_hash" not in profile
    assert profile["id"] == customer_id


def test_stock_adjustments_history_and_storefront_consistency(
    client: TestClient, csrf_headers: dict[str, str]
) -> None:
    csrf_headers = _login_admin(client, csrf_headers)
    product = _create_catalogue(client, csrf_headers)
    variant = product["variants"][0]
    variant_id = variant["id"]

    restock = client.post(
        f"/api/v1/admin/inventory/variants/{variant_id}/adjust",
        json={"stock_quantity": 9, "reason": "restock", "note": "Warehouse delivery"},
        headers=csrf_headers,
    )
    assert restock.status_code == 200
    assert restock.json()["stock_quantity"] == 9

    public = client.get("/api/v1/products/studio-oxford-shirt")
    assert public.status_code == 200
    public_variant = next(item for item in public.json()["variants"] if item["sku"] == variant["sku"])
    assert public_variant["stock_quantity"] == 9

    damaged = client.post(
        f"/api/v1/admin/inventory/variants/{variant_id}/adjust",
        json={"stock_quantity": 2, "reason": "damaged"},
        headers=csrf_headers,
    )
    assert damaged.status_code == 200
    assert damaged.json()["stock_quantity"] == 2

    history = client.get("/api/v1/admin/inventory/movements", params={"variant_id": variant_id, "page_size": 20})
    assert history.status_code == 200
    reasons = [item["reason"] for item in history.json()["items"]]
    assert "restock" in reasons
    assert "damaged" in reasons
    latest = history.json()["items"][0]
    assert latest["quantity_after"] == 2
    assert latest["admin_name"] == "UrbanCart Owner"
    assert latest["created_at"]

    unchanged = client.post(
        f"/api/v1/admin/inventory/variants/{variant_id}/adjust",
        json={"stock_quantity": 2, "reason": "correction"},
        headers=csrf_headers,
    )
    assert unchanged.status_code == 400
    assert unchanged.json()["error"]["code"] == "STOCK_UNCHANGED"

    bad_restock = client.post(
        f"/api/v1/admin/inventory/variants/{variant_id}/adjust",
        json={"stock_quantity": 1, "reason": "restock"},
        headers=csrf_headers,
    )
    assert bad_restock.status_code == 400
    assert bad_restock.json()["error"]["code"] == "INVALID_ADJUSTMENT"


def test_negative_stock_is_rejected(client: TestClient, csrf_headers: dict[str, str]) -> None:
    csrf_headers = _login_admin(client, csrf_headers)
    product = _create_catalogue(client, csrf_headers)
    variant_id = product["variants"][0]["id"]
    response = client.post(
        f"/api/v1/admin/inventory/variants/{variant_id}/adjust",
        json={"stock_quantity": -1, "reason": "correction"},
        headers=csrf_headers,
    )
    assert response.status_code in {400, 422}
    current = client.get("/api/v1/admin/products/" + product["id"]).json()
    assert current["variants"][0]["stock_quantity"] >= 0


def test_concurrent_stock_updates_keep_history_consistent(
    client: TestClient, csrf_headers: dict[str, str]
) -> None:
    csrf_headers = _login_admin(client, csrf_headers)
    product = _create_catalogue(client, csrf_headers)
    variant_id = UUID(product["variants"][1]["id"])

    db: Session = SessionLocal()
    try:
        admin = db.query(User).filter(User.role == "admin").one()
        admin_id = admin.id
        set_variant_stock(db, variant_id, stock_quantity=10, reason="correction", admin_user_id=admin_id)
    finally:
        db.close()

    def apply(target: int) -> int:
        session = SessionLocal()
        try:
            variant = set_variant_stock(
                session,
                variant_id,
                stock_quantity=target,
                reason="correction",
                admin_user_id=admin_id,
            )
            return variant.stock_quantity
        except HTTPException:
            session.rollback()
            raise
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(apply, (8, 6)))

    assert set(results) <= {8, 6}
    final = client.get(f"/api/v1/admin/products/{product['id']}").json()
    final_stock = next(item["stock_quantity"] for item in final["variants"] if item["id"] == str(variant_id))
    assert final_stock in {8, 6}

    history = client.get("/api/v1/admin/inventory/movements", params={"variant_id": str(variant_id), "page_size": 20}).json()
    after_values = [item["quantity_after"] for item in history["items"]]
    assert final_stock in after_values
    assert all(item["quantity_after"] >= 0 for item in history["items"])
    chronological = list(reversed(history["items"]))
    for previous, current in zip(chronological, chronological[1:]):
        assert current["quantity_before"] == previous["quantity_after"]


def test_inventory_filters_summary_and_threshold(client: TestClient, csrf_headers: dict[str, str]) -> None:
    csrf_headers = _login_admin(client, csrf_headers)
    product = _create_catalogue(client, csrf_headers)
    sku = next(item["sku"] for item in product["variants"] if item["size"] == "S")

    listed = client.get("/api/v1/admin/inventory", params={"q": sku, "status": "active", "stock_status": "low_stock"})
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1
    assert listed.json()["items"][0]["thumbnail_url"] is None or listed.json()["items"][0]["thumbnail_url"].startswith("/")
    assert listed.json()["items"][0]["product_status"] == "active"

    summary = client.get("/api/v1/admin/inventory/summary")
    assert summary.status_code == 200
    assert summary.json()["published_stock_units"] == 12
    assert summary.json()["draft_stock_units"] == 0
    assert summary.json()["low_stock_threshold"] == 5

    updated = client.patch("/api/v1/admin/inventory/settings", json={"low_stock_threshold": 1}, headers=csrf_headers)
    assert updated.status_code == 200
    assert updated.json()["low_stock_threshold"] == 1
    dashboard = client.get("/api/v1/admin/dashboard").json()
    assert dashboard["low_stock_threshold"] == 1
    assert dashboard["published_stock_units"] == 12
    assert dashboard["draft_stock_units"] == 0


def test_customer_search_pagination_and_privacy(
    client: TestClient, csrf_headers: dict[str, str], mailbox
) -> None:
    _register_customer(client, csrf_headers, mailbox)
    logout = client.post("/api/v1/auth/logout", headers=_csrf(client))
    assert logout.status_code == 204
    client.get("/api/v1/auth/csrf")
    csrf_headers = _csrf(client)

    db: Session = SessionLocal()
    try:
        db.add(
            User(
                email="neha@example.com",
                password_hash=hash_password("correcthorse"),
                full_name="Neha Kapoor",
                role="customer",
                is_active=True,
                email_verified=False,
            )
        )
        db.commit()
    finally:
        db.close()

    csrf_headers = _login_admin(client, csrf_headers)
    listing = client.get("/api/v1/admin/customers", params={"page_size": 1, "sort": "name_asc"})
    assert listing.status_code == 200
    assert listing.json()["registered_customers"] == 2
    assert listing.json()["total"] == 2
    assert listing.json()["page_size"] == 1
    assert len(listing.json()["items"]) == 1
    emails = {item["email"] for item in listing.json()["items"]}
    assert "owner@example.com" not in emails

    search = client.get("/api/v1/admin/customers", params={"q": "Neha"})
    assert search.status_code == 200
    assert search.json()["total"] == 1
    assert search.json()["items"][0]["full_name"] == "Neha Kapoor"
    assert search.json()["items"][0]["email_verified"] is False

    verified = client.get("/api/v1/admin/customers", params={"email_verified": True})
    assert verified.json()["total"] == 1
    assert verified.json()["items"][0]["email"] == "asha@example.com"

    customer_id = verified.json()["items"][0]["id"]
    detail = client.get(f"/api/v1/admin/customers/{customer_id}")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["email"] == "asha@example.com"
    assert "password" in payload["auth_providers"]
    for field in FORBIDDEN_CUSTOMER_FIELDS:
        assert field not in payload
        assert field not in verified.json()["items"][0]

    admin_id = None
    db = SessionLocal()
    try:
        admin_id = str(db.query(User).filter(User.role == "admin").one().id)
    finally:
        db.close()
    hidden_admin = client.get(f"/api/v1/admin/customers/{admin_id}")
    assert hidden_admin.status_code == 404

    dashboard = client.get("/api/v1/admin/dashboard").json()
    assert dashboard["registered_customers"] == 2
    assert dashboard["verified_customers"] == 1
    assert dashboard["unverified_customers"] == 1
    assert "order_count" not in payload
    assert "spend_paise" not in payload

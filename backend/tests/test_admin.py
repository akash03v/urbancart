from io import BytesIO
from uuid import uuid4

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.modules.auth.service import create_admin_user
from app.modules.users.models import User

ADMIN_EMAIL = "owner@example.com"
ADMIN_PASSWORD = "admin-password"


def _image_bytes(fmt: str = "JPEG") -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (24, 32), color=(180, 140, 90)).save(buffer, format=fmt)
    return buffer.getvalue()


def _create_admin() -> None:
    db: Session = SessionLocal()
    try:
        db.add(
            User(
                id=uuid4(),
                email=ADMIN_EMAIL,
                password_hash=hash_password(ADMIN_PASSWORD),
                full_name="UrbanCart Owner",
                role="admin",
                is_active=True,
                email_verified=True,
            )
        )
        db.commit()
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


def test_unauthenticated_admin_apis_are_denied(client: TestClient) -> None:
    for path in ("/api/v1/admin/session", "/api/v1/admin/dashboard", "/api/v1/admin/products", "/api/v1/admin/categories"):
        response = client.get(path)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_customer_cannot_use_admin_catalogue_apis(
    client: TestClient, csrf_headers: dict[str, str], mailbox
) -> None:
    _register_customer(client, csrf_headers, mailbox)
    assert client.get("/api/v1/admin/dashboard").status_code == 403
    create = client.post("/api/v1/admin/categories", json=_category_payload(), headers=_csrf(client))
    assert create.status_code == 403
    assert create.json()["error"]["code"] == "FORBIDDEN"


def test_admin_dashboard_uses_database_counts(client: TestClient, csrf_headers: dict[str, str]) -> None:
    csrf_headers = _login_admin(client, csrf_headers)
    empty = client.get("/api/v1/admin/dashboard")
    assert empty.status_code == 200
    assert empty.json()["total_products"] == 0
    assert "revenue_paise" not in empty.json()

    category = client.post("/api/v1/admin/categories", json=_category_payload(), headers=csrf_headers)
    assert category.status_code == 201
    product = client.post(
        "/api/v1/admin/products",
        json=_product_payload(category.json()["id"]),
        headers=csrf_headers,
    )
    assert product.status_code == 201
    summary = client.get("/api/v1/admin/dashboard").json()
    assert summary["total_products"] == 1
    assert summary["draft_products"] == 1
    assert summary["active_products"] == 0
    assert summary["total_categories"] == 1
    assert summary["in_stock_products"] == 1
    assert summary["low_stock_products"] == 1
    assert summary["low_stock_threshold"] == 5


def test_admin_product_lifecycle_and_storefront_visibility(
    client: TestClient, csrf_headers: dict[str, str]
) -> None:
    csrf_headers = _login_admin(client, csrf_headers)
    category = client.post("/api/v1/admin/categories", json=_category_payload(), headers=csrf_headers).json()
    created = client.post("/api/v1/admin/products", json=_product_payload(category["id"]), headers=csrf_headers)
    assert created.status_code == 201
    product_id = created.json()["id"]
    assert client.get("/api/v1/products/studio-oxford-shirt").status_code == 404

    published = client.patch(
        f"/api/v1/admin/products/{product_id}",
        json=_product_payload(category["id"], status="active", name="Studio Oxford Shirt"),
        headers=csrf_headers,
    )
    assert published.status_code == 200
    public = client.get("/api/v1/products/studio-oxford-shirt")
    assert public.status_code == 200
    assert public.json()["name"] == "Studio Oxford Shirt"
    assert public.json()["variants"][0]["sku"].startswith("STUDIOOX-WHI-")

    listed = client.get("/api/v1/admin/products", params={"q": "oxford", "status": "active"})
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    archived = client.post(f"/api/v1/admin/products/{product_id}/archive", headers=csrf_headers)
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"
    assert client.get("/api/v1/products/studio-oxford-shirt").status_code == 404

    restored = client.post(f"/api/v1/admin/products/{product_id}/restore", headers=csrf_headers)
    assert restored.status_code == 200
    assert restored.json()["status"] == "draft"
    assert client.get("/api/v1/products/studio-oxford-shirt").status_code == 404

    edited = client.patch(
        f"/api/v1/admin/products/{product_id}",
        json=_product_payload(
            category["id"],
            status="active",
            name="Studio Oxford Shirt Edited",
            variants=[
                {"size": "S", "sku": "STUDIOOX-WHI-S", "stock_quantity": 0},
                {"size": "M", "sku": "STUDIOOX-WHI-M", "stock_quantity": 0},
            ],
        ),
        headers=csrf_headers,
    )
    assert edited.status_code == 200
    public_edited = client.get("/api/v1/products/studio-oxford-shirt")
    assert public_edited.status_code == 200
    assert public_edited.json()["name"] == "Studio Oxford Shirt Edited"
    assert public_edited.json()["in_stock"] is False


def test_invalid_price_and_duplicate_sku(client: TestClient, csrf_headers: dict[str, str]) -> None:
    csrf_headers = _login_admin(client, csrf_headers)
    category_id = client.post("/api/v1/admin/categories", json=_category_payload(), headers=csrf_headers).json()["id"]
    bad_price = client.post(
        "/api/v1/admin/products",
        json=_product_payload(category_id, sale_price_paise=249900),
        headers=csrf_headers,
    )
    assert bad_price.status_code == 400
    assert bad_price.json()["error"]["code"] == "INVALID_PRICE"

    first = client.post("/api/v1/admin/products", json=_product_payload(category_id), headers=csrf_headers)
    assert first.status_code == 201
    duplicate = client.post(
        "/api/v1/admin/products",
        json=_product_payload(category_id, slug="studio-oxford-shirt-two", name="Studio Oxford Two"),
        headers=csrf_headers,
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "SKU_TAKEN"


def test_category_cycle_and_delete_protection(client: TestClient, csrf_headers: dict[str, str]) -> None:
    csrf_headers = _login_admin(client, csrf_headers)
    parent = client.post("/api/v1/admin/categories", json=_category_payload(), headers=csrf_headers).json()
    child = client.post(
        "/api/v1/admin/categories",
        json=_category_payload(name="Oxford Shirts", slug="oxford-shirts", parent_id=parent["id"]),
        headers=csrf_headers,
    ).json()
    cycle = client.patch(
        f"/api/v1/admin/categories/{parent['id']}",
        json={"parent_id": child["id"]},
        headers=csrf_headers,
    )
    assert cycle.status_code == 400
    assert cycle.json()["error"]["code"] == "CIRCULAR_CATEGORY"

    product = client.post(
        "/api/v1/admin/products",
        json=_product_payload(child["id"]),
        headers=csrf_headers,
    )
    assert product.status_code == 201
    blocked = client.delete(f"/api/v1/admin/categories/{child['id']}", headers=csrf_headers)
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "CATEGORY_IN_USE"

    renamed = client.patch(
        f"/api/v1/admin/categories/{parent['id']}",
        json={"name": "Studio Shirts Edited", "slug": "studio-shirts-edited", "is_active": True},
        headers=csrf_headers,
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Studio Shirts Edited"
    assert renamed.json()["slug"] == "studio-shirts-edited"

    unused = client.post(
        "/api/v1/admin/categories",
        json=_category_payload(name="Unused", slug="unused-category"),
        headers=csrf_headers,
    ).json()
    deleted = client.delete(f"/api/v1/admin/categories/{unused['id']}", headers=csrf_headers)
    assert deleted.status_code == 204


def test_valid_and_invalid_image_uploads(client: TestClient, csrf_headers: dict[str, str]) -> None:
    csrf_headers = _login_admin(client, csrf_headers)
    category_id = client.post("/api/v1/admin/categories", json=_category_payload(), headers=csrf_headers).json()["id"]
    product = client.post(
        "/api/v1/admin/products",
        json=_product_payload(category_id, status="active"),
        headers=csrf_headers,
    ).json()
    product_id = product["id"]

    uploaded = client.post(
        f"/api/v1/admin/products/{product_id}/images",
        headers=csrf_headers,
        data={"alt_text": "White oxford shirt front view", "view_kind": "front"},
        files={"file": ("shirt.jpg", _image_bytes("JPEG"), "image/jpeg")},
    )
    assert uploaded.status_code == 201
    image = uploaded.json()["images"][0]
    assert image["is_primary"] is True
    assert image["url"].startswith("/media/")
    media = client.get(image["url"])
    assert media.status_code == 200
    assert media.headers["content-type"].startswith("image/jpeg")

    public = client.get("/api/v1/products/studio-oxford-shirt")
    assert public.status_code == 200
    assert public.json()["images"][0]["url"] == image["url"]

    rejected = client.post(
        f"/api/v1/admin/products/{product_id}/images",
        headers=csrf_headers,
        data={"alt_text": "Not an image", "view_kind": "front"},
        files={"file": ("notes.jpg", b"this is not an image", "image/jpeg")},
    )
    assert rejected.status_code == 400
    assert rejected.json()["error"]["code"] == "INVALID_IMAGE"

    traversal = client.get("/media/../app/main.py")
    assert traversal.status_code == 404

    second = client.post(
        f"/api/v1/admin/products/{product_id}/images",
        headers=csrf_headers,
        data={"alt_text": "White oxford shirt side view", "view_kind": "angle"},
        files={"file": ("shirt-side.webp", _image_bytes("WEBP"), "image/webp")},
    )
    assert second.status_code == 201
    image_ids = [item["id"] for item in second.json()["images"]]
    reordered = client.patch(
        f"/api/v1/admin/products/{product_id}/images/order",
        json={"image_ids": list(reversed(image_ids))},
        headers=csrf_headers,
    )
    assert reordered.status_code == 200
    assert [item["id"] for item in reordered.json()["images"]] == list(reversed(image_ids))
    public_gallery = client.get("/api/v1/products/studio-oxford-shirt")
    assert [item["id"] for item in public_gallery.json()["images"]] == list(reversed(image_ids))

    replaced = client.post(
        f"/api/v1/admin/products/{product_id}/images/{image['id']}/replace",
        headers=csrf_headers,
        files={"file": ("shirt.png", _image_bytes("PNG"), "image/png")},
    )
    assert replaced.status_code == 200
    replaced_image = next(item for item in replaced.json()["images"] if item["id"] == image["id"])
    assert replaced_image["url"].endswith(".png")

    updated = client.patch(
        f"/api/v1/admin/products/{product_id}/images/{image['id']}",
        json={"alt_text": "White oxford shirt, updated alt text", "is_primary": True},
        headers=csrf_headers,
    )
    assert updated.status_code == 200
    updated_image = next(item for item in updated.json()["images"] if item["id"] == image["id"])
    assert updated_image["alt_text"].startswith("White oxford shirt, updated")
    assert updated_image["is_primary"] is True

    remaining_ids = [item["id"] for item in replaced.json()["images"]]
    for image_id in remaining_ids:
        removed = client.delete(
            f"/api/v1/admin/products/{product_id}/images/{image_id}",
            headers=csrf_headers,
        )
        assert removed.status_code == 200
    assert client.get(f"/api/v1/admin/products/{product_id}").json()["images"] == []


def test_inventory_matches_dashboard_and_database(client: TestClient, csrf_headers: dict[str, str]) -> None:
    csrf_headers = _login_admin(client, csrf_headers)
    category_id = client.post("/api/v1/admin/categories", json=_category_payload(), headers=csrf_headers).json()["id"]
    created = client.post("/api/v1/admin/products", json=_product_payload(category_id), headers=csrf_headers)
    assert created.status_code == 201

    summary = client.get("/api/v1/admin/dashboard").json()
    inventory = client.get("/api/v1/admin/inventory", params={"low_stock": True, "page_size": 100})
    assert inventory.status_code == 200
    assert inventory.json()["low_stock_threshold"] == summary["low_stock_threshold"] == 5
    assert inventory.json()["total"] >= 1
    assert all(item["low_stock"] is True for item in inventory.json()["items"])
    assert summary["total_products"] == 1
    assert summary["in_stock_products"] == 1
    assert summary["low_stock_products"] == 1
    assert summary["out_of_stock_products"] == 0


def test_create_admin_user_does_not_promote_customers(client: TestClient) -> None:
    db: Session = SessionLocal()
    try:
        db.add(
            User(
                email="asha@example.com",
                password_hash=hash_password("correcthorse"),
                full_name="Asha Mehta",
                role="customer",
                is_active=True,
                email_verified=True,
            )
        )
        db.commit()
        try:
            create_admin_user(db, email="asha@example.com", password="admin-password", full_name="Asha Mehta")
            raise AssertionError("Existing customer accounts must not be promoted.")
        except ValueError as exc:
            assert "already exists" in str(exc)
        customer = db.query(User).filter(User.email == "asha@example.com").one()
        assert customer.role == "customer"
    finally:
        db.close()

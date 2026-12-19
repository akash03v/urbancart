from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.modules.catalog.models import Category, Product, ProductImage, ProductVariant
from app.modules.catalog.seed import seed_catalog
from app.modules.catalog.seed_data import PRODUCTS


def _seed() -> None:
    db = SessionLocal()
    try:
        seed_catalog(db)
    finally:
        db.close()


def test_seed_creates_at_least_forty_active_products(client: TestClient) -> None:
    _seed()
    response = client.get("/api/v1/products", params={"page_size": 100})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 40
    assert len(body["items"]) == min(body["total"], 100)
    assert all(item["slug"] not in {"draft-archive-tee", "archived-court-sneaker"} for item in body["items"])


def test_seed_is_idempotent(client: TestClient) -> None:
    _seed()
    first = client.get("/api/v1/products", params={"page_size": 1}).json()["total"]
    _seed()
    second = client.get("/api/v1/products", params={"page_size": 1}).json()["total"]
    db = SessionLocal()
    try:
        product_rows = db.query(Product).count()
        variant_rows = db.query(ProductVariant).count()
    finally:
        db.close()
    assert first == second
    assert product_rows == len(PRODUCTS)
    assert variant_rows > product_rows


def test_categories_return_parent_child_tree(client: TestClient) -> None:
    _seed()
    response = client.get("/api/v1/categories")
    assert response.status_code == 200
    items = response.json()["items"]
    slugs = {item["slug"] for item in items}
    assert {"mens-fashion", "womens-fashion", "footwear", "bags", "accessories"} <= slugs
    mens = next(item for item in items if item["slug"] == "mens-fashion")
    assert any(child["slug"] == "mens-t-shirts" for child in mens["children"])


def test_product_detail_includes_variants_images_and_paise(client: TestClient) -> None:
    _seed()
    response = client.get("/api/v1/products/harbour-cotton-crew-tee")
    assert response.status_code == 200
    body = response.json()
    assert body["brand"] == "Harbour"
    assert body["images"]
    assert body["variants"]
    variant = body["variants"][0]
    assert variant["price_paise"] == 89900
    assert variant["regular_price_paise"] == 119900
    assert variant["discounted_price_paise"] == 89900
    assert "sku" in variant
    assert body["category"]["slug"] == "mens-t-shirts"


def test_unknown_or_inactive_slug_returns_404(client: TestClient) -> None:
    _seed()
    missing = client.get("/api/v1/products/does-not-exist")
    draft = client.get("/api/v1/products/draft-archive-tee")
    archived = client.get("/api/v1/products/archived-court-sneaker")
    assert missing.status_code == 404
    assert draft.status_code == 404
    assert archived.status_code == 404
    assert missing.json()["error"]["code"] == "PRODUCT_NOT_FOUND"


def test_search_matches_name_brand_and_description(client: TestClient) -> None:
    _seed()
    by_name = client.get("/api/v1/products", params={"q": "Harbour Cotton"})
    by_brand = client.get("/api/v1/products", params={"q": "Kite Denim"})
    by_description = client.get("/api/v1/products", params={"q": " Bias-cut slip dress ".strip()})
    assert by_name.json()["total"] >= 1
    assert any(item["slug"] == "harbour-cotton-crew-tee" for item in by_name.json()["items"])
    assert by_brand.json()["total"] >= 2
    assert any(item["slug"] == "lumen-slip-dress" for item in by_description.json()["items"])


def test_filters_by_category_size_colour_price_and_stock(client: TestClient) -> None:
    _seed()
    category = client.get("/api/v1/products", params={"category": "sneakers", "page_size": 50})
    parent = client.get("/api/v1/products", params={"category": "footwear", "page_size": 50})
    size = client.get("/api/v1/products", params={"size": "M", "page_size": 50})
    colour = client.get("/api/v1/products", params={"colour": "Black", "page_size": 50})
    priced = client.get("/api/v1/products", params={"min_price_paise": 400000, "max_price_paise": 500000, "page_size": 50})
    in_stock = client.get("/api/v1/products", params={"in_stock": True, "page_size": 50})

    assert category.json()["total"] >= 3
    assert parent.json()["total"] > category.json()["total"]
    assert all(item["category_slug"] == "sneakers" for item in category.json()["items"])
    assert size.json()["total"] >= 1
    assert colour.json()["total"] >= 1
    assert priced.json()["total"] >= 1
    assert all(400000 <= item["min_price_paise"] <= 500000 for item in priced.json()["items"])
    assert all(item["in_stock"] is True for item in in_stock.json()["items"])


def test_sort_and_pagination(client: TestClient) -> None:
    _seed()
    newest = client.get("/api/v1/products", params={"sort": "newest", "page": 1, "page_size": 5})
    page_two = client.get("/api/v1/products", params={"sort": "newest", "page": 2, "page_size": 5})
    cheap = client.get("/api/v1/products", params={"sort": "price_asc", "page_size": 10})
    expensive = client.get("/api/v1/products", params={"sort": "price_desc", "page_size": 10})

    assert newest.status_code == 200
    assert newest.json()["page"] == 1
    assert newest.json()["page_size"] == 5
    assert len(newest.json()["items"]) == 5
    assert {item["slug"] for item in newest.json()["items"]}.isdisjoint({item["slug"] for item in page_two.json()["items"]})
    cheap_prices = [item["min_price_paise"] for item in cheap.json()["items"]]
    expensive_prices = [item["min_price_paise"] for item in expensive.json()["items"]]
    assert cheap_prices == sorted(cheap_prices)
    assert expensive_prices == sorted(expensive_prices, reverse=True)


def test_featured_and_new_arrival_filters(client: TestClient) -> None:
    _seed()
    featured = client.get("/api/v1/products", params={"featured": True, "page_size": 50})
    arrivals = client.get("/api/v1/products", params={"new_arrival": True, "page_size": 50})
    assert featured.json()["total"] >= 1
    assert arrivals.json()["total"] >= 1
    assert all(item["is_featured"] is True for item in featured.json()["items"])
    assert all(item["is_new_arrival"] is True for item in arrivals.json()["items"])


def test_invalid_sort_and_price_range_are_rejected(client: TestClient) -> None:
    bad_sort = client.get("/api/v1/products", params={"sort": "rating"})
    bad_price = client.get("/api/v1/products", params={"min_price_paise": 5000, "max_price_paise": 1000})
    assert bad_sort.status_code == 400
    assert bad_price.status_code == 400


def test_variant_constraints_and_relationships() -> None:
    db: Session = SessionLocal()
    try:
        category = Category(name="Test", slug="test-category")
        db.add(category)
        db.flush()
        product = Product(
            category_id=category.id,
            name="Constraint Tee",
            slug="constraint-tee",
            description="Used to verify catalogue constraints.",
            brand="Test",
            status="active",
        )
        db.add(product)
        db.flush()
        db.add(
            ProductVariant(
                product_id=product.id,
                sku="UNIQUE-SKU-1",
                color="Black",
                size="M",
                price_paise=10000,
                compare_at_price_paise=12000,
                stock_quantity=2,
            )
        )
        db.add(
            ProductImage(
                product_id=product.id,
                url="https://placehold.co/800x1000/png?text=Placeholder",
                alt_text="Temporary placeholder image",
                is_primary=True,
            )
        )
        db.commit()

        db.add(
            ProductVariant(
                product_id=product.id,
                sku="UNIQUE-SKU-1",
                color="White",
                size="L",
                price_paise=10000,
                stock_quantity=1,
            )
        )
        try:
            db.commit()
            raise AssertionError("Duplicate SKU should fail")
        except IntegrityError:
            db.rollback()

        db.add(
            ProductVariant(
                product_id=product.id,
                sku="NEG-PRICE",
                price_paise=-1,
                stock_quantity=1,
            )
        )
        try:
            db.commit()
            raise AssertionError("Negative price should fail")
        except IntegrityError:
            db.rollback()

        db.add(
            ProductVariant(
                product_id=product.id,
                sku="BAD-COMPARE",
                price_paise=20000,
                compare_at_price_paise=10000,
                stock_quantity=1,
            )
        )
        try:
            db.commit()
            raise AssertionError("Compare-at price below selling price should fail")
        except IntegrityError:
            db.rollback()

        db.add(
            ProductImage(
                product_id=product.id,
                url="https://placehold.co/800x1000/png?text=Placeholder+2",
                alt_text="Temporary placeholder image",
                is_primary=True,
            )
        )
        try:
            db.commit()
            raise AssertionError("Two primary images should fail")
        except IntegrityError:
            db.rollback()

        saved = db.query(Product).filter(Product.slug == "constraint-tee").one()
        assert saved.category.slug == "test-category"
        assert len(saved.variants) == 1
        assert saved.images[0].is_primary is True
    finally:
        db.close()

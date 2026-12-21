from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.pagination import pagination_params
from app.core.database import get_db
from app.modules.catalog.schemas import (
    CatalogFiltersResponse,
    CategoryListResponse,
    ProductDetail,
    ProductListResponse,
    RelatedProductsResponse,
)
from app.modules.catalog.service import (
    get_product_by_slug,
    list_categories,
    list_filters,
    list_products,
    list_related_products,
)

router = APIRouter(tags=["catalog"])


@router.get("/categories", response_model=CategoryListResponse)
def get_categories(db: Session = Depends(get_db)) -> CategoryListResponse:
    return CategoryListResponse(items=list_categories(db))


@router.get("/catalog/filters", response_model=CatalogFiltersResponse)
def get_catalog_filters(
    db: Session = Depends(get_db),
    category: str | None = Query(default=None, max_length=100),
) -> CatalogFiltersResponse:
    return list_filters(db, category=category)


@router.get("/products", response_model=ProductListResponse)
def get_products(
    db: Session = Depends(get_db),
    pagination: tuple[int, int] = Depends(pagination_params),
    q: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=100),
    size: str | None = Query(default=None, max_length=40),
    size_system: str | None = Query(default=None, max_length=20),
    color: str | None = Query(default=None, max_length=40),
    colour: str | None = Query(default=None, max_length=40),
    min_price_paise: int | None = Query(default=None, ge=0),
    max_price_paise: int | None = Query(default=None, ge=0),
    in_stock: bool | None = Query(default=None),
    featured: bool | None = Query(default=None),
    new_arrival: bool | None = Query(default=None),
    sort: str = Query(default="newest"),
) -> ProductListResponse:
    page, page_size = pagination
    return list_products(
        db,
        q=q,
        category=category,
        size=size,
        size_system=size_system,
        color=color or colour,
        min_price_paise=min_price_paise,
        max_price_paise=max_price_paise,
        in_stock=in_stock,
        featured=featured,
        new_arrival=new_arrival,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/products/{slug}/related", response_model=RelatedProductsResponse)
def get_related_products(
    slug: str,
    db: Session = Depends(get_db),
    limit: int = Query(default=8, ge=4, le=8),
) -> RelatedProductsResponse:
    return list_related_products(db, slug, limit=limit)


@router.get("/products/{slug}", response_model=ProductDetail)
def get_product(slug: str, db: Session = Depends(get_db)) -> ProductDetail:
    return get_product_by_slug(db, slug)

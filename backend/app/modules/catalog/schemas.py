from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CategoryNode(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    description: str | None = None
    size_system: str = "clothing"
    product_count: int = 0
    children: list["CategoryNode"] = Field(default_factory=list)


class CategoryListResponse(BaseModel):
    items: list[CategoryNode]


class SizeGroup(BaseModel):
    system: str
    label: str
    sizes: list[str]


class CatalogFiltersResponse(BaseModel):
    sizes: list[str]
    size_groups: list[SizeGroup]
    colors: list[str]
    min_price_paise: int
    max_price_paise: int
    category: str | None = None


class ProductImagePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    url: str
    alt_text: str
    sort_order: int
    is_primary: bool
    color: str | None = None
    view_kind: str = "front"


class ProductVariantPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sku: str
    color: str | None
    color_hex: str | None = None
    size: str | None
    price_paise: int
    compare_at_price_paise: int | None
    regular_price_paise: int
    discounted_price_paise: int | None
    stock_quantity: int
    in_stock: bool


class ProductListItem(BaseModel):
    id: UUID
    name: str
    slug: str
    brand: str
    category_slug: str
    primary_image_url: str | None
    min_price_paise: int
    compare_at_price_paise: int | None
    regular_price_paise: int
    discounted_price_paise: int | None
    in_stock: bool
    is_featured: bool
    is_new_arrival: bool


class ProductListResponse(BaseModel):
    items: list[ProductListItem]
    page: int
    page_size: int
    total: int


class ProductDetail(BaseModel):
    id: UUID
    name: str
    slug: str
    description: str
    brand: str
    status: str
    style: str | None = None
    is_featured: bool
    is_new_arrival: bool
    category: CategoryNode
    images: list[ProductImagePublic]
    variants: list[ProductVariantPublic]
    min_price_paise: int
    compare_at_price_paise: int | None
    in_stock: bool
    average_rating: float = 0
    rating_count: int = 0
    rating_distribution: dict[str, int] = {}


class RelatedProductsResponse(BaseModel):
    items: list[ProductListItem]


CategoryNode.model_rebuild()

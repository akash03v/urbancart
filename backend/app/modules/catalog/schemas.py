from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CategoryNode(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    description: str | None = None
    children: list["CategoryNode"] = Field(default_factory=list)


class CategoryListResponse(BaseModel):
    items: list[CategoryNode]


class ProductImagePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    url: str
    alt_text: str
    sort_order: int
    is_primary: bool


class ProductVariantPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sku: str
    color: str | None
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
    is_featured: bool
    is_new_arrival: bool
    category: CategoryNode
    images: list[ProductImagePublic]
    variants: list[ProductVariantPublic]
    min_price_paise: int
    compare_at_price_paise: int | None
    in_stock: bool


CategoryNode.model_rebuild()

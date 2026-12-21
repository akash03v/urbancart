from uuid import UUID

from pydantic import BaseModel, Field


class WishlistItemWrite(BaseModel):
    product_id: UUID


class WishlistMoveToCart(BaseModel):
    variant_id: UUID
    quantity: int = Field(default=1, ge=1, le=99)


class WishlistVariantOption(BaseModel):
    id: UUID
    size: str | None
    sku: str
    stock_quantity: int
    in_stock: bool
    price_paise: int


class WishlistProduct(BaseModel):
    product_id: UUID
    name: str
    slug: str
    brand: str
    image_url: str | None
    min_price_paise: int
    regular_price_paise: int
    discounted_price_paise: int | None
    in_stock: bool
    variants: list[WishlistVariantOption]


class WishlistResponse(BaseModel):
    items: list[WishlistProduct]
    item_count: int
    product_ids: list[UUID]

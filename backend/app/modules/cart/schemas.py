from uuid import UUID

from pydantic import BaseModel, Field


class CartItemWrite(BaseModel):
    variant_id: UUID
    quantity: int = Field(ge=1, le=99)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=99)


class CartCouponWrite(BaseModel):
    code: str = Field(min_length=1, max_length=40)


class CartLine(BaseModel):
    id: UUID
    variant_id: UUID
    product_id: UUID
    product_name: str
    product_slug: str
    variant_label: str
    sku: str
    size: str | None
    unit_price_paise: int
    quantity: int
    line_total_paise: int
    stock_quantity: int
    image_url: str | None
    available: bool


class AppliedCoupon(BaseModel):
    code: str
    discount_paise: int
    description: str | None = None


class CartResponse(BaseModel):
    items: list[CartLine]
    item_count: int
    subtotal_paise: int
    discount_paise: int
    total_paise: int
    coupon: AppliedCoupon | None = None
    coupon_error: str | None = None
    checkout_available: bool = False

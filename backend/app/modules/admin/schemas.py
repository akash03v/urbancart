from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
SKU_PATTERN = r"^[A-Z0-9][A-Z0-9_-]{1,62}$"
HEX_PATTERN = r"^#[0-9A-Fa-f]{6}$"
SIZE_SYSTEMS = ("clothing", "waist", "footwear", "belt", "one_size")
PRODUCT_WRITE_STATUSES = ("draft", "active")
VIEW_KINDS = ("front", "detail", "angle", "worn")


class InventoryMovementItem(BaseModel):
    id: UUID
    variant_id: UUID
    product_id: UUID
    product_name: str
    sku: str
    size: str | None
    reason: str
    quantity_before: int
    quantity_after: int
    quantity_delta: int
    note: str | None
    admin_name: str | None
    created_at: datetime


class LowStockAlert(BaseModel):
    variant_id: UUID
    product_id: UUID
    product_name: str
    sku: str
    size: str | None
    stock_quantity: int
    product_status: str


class DashboardSummary(BaseModel):
    total_products: int
    active_products: int
    draft_products: int
    archived_products: int
    total_categories: int
    active_categories: int
    in_stock_products: int
    out_of_stock_products: int
    low_stock_products: int
    low_stock_threshold: int
    registered_customers: int
    verified_customers: int
    unverified_customers: int
    published_stock_units: int
    draft_stock_units: int
    archived_stock_units: int
    low_stock_alerts: list[LowStockAlert]
    recent_movements: list[InventoryMovementItem]
    order_count: int = 0
    pending_payment_count: int = 0
    pending_payment_amount_paise: int = 0
    paid_order_count: int = 0
    cancelled_order_count: int = 0
    paid_revenue_paise: int = 0
    test_paid_revenue_paise: int = 0
    test_order_count: int = 0


class AdminCategory(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    parent_id: UUID | None
    name: str
    slug: str
    description: str | None
    is_active: bool
    sort_order: int
    size_system: str
    product_count: int = 0
    child_count: int = 0


class AdminCategoryListResponse(BaseModel):
    items: list[AdminCategory]


class CategoryWrite(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    slug: str = Field(min_length=2, max_length=100, pattern=SLUG_PATTERN)
    description: str | None = Field(default=None, max_length=2000)
    parent_id: UUID | None = None
    is_active: bool = True
    sort_order: int = Field(default=0, ge=0, le=10_000)
    size_system: str = Field(default="clothing")

    @field_validator("name", "slug")
    @classmethod
    def strip_required(cls, value: str) -> str:
        return value.strip()

    @field_validator("description")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("size_system")
    @classmethod
    def validate_size_system(cls, value: str) -> str:
        if value not in SIZE_SYSTEMS:
            raise ValueError("Choose a valid size system.")
        return value


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    slug: str | None = Field(default=None, min_length=2, max_length=100, pattern=SLUG_PATTERN)
    description: str | None = Field(default=None, max_length=2000)
    parent_id: UUID | None = None
    is_active: bool | None = None
    sort_order: int | None = Field(default=None, ge=0, le=10_000)
    size_system: str | None = None

    @field_validator("name", "slug")
    @classmethod
    def strip_optional_required(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("size_system")
    @classmethod
    def validate_size_system(cls, value: str | None) -> str | None:
        if value is not None and value not in SIZE_SYSTEMS:
            raise ValueError("Choose a valid size system.")
        return value


class AdminVariantWrite(BaseModel):
    size: str = Field(min_length=1, max_length=40)
    sku: str = Field(min_length=2, max_length=64, pattern=SKU_PATTERN)
    stock_quantity: int = Field(ge=0, le=1_000_000)

    @field_validator("size")
    @classmethod
    def strip_size(cls, value: str) -> str:
        return value.strip()

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, value: str) -> str:
        return value.strip().upper()


class AdminProductWrite(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=2, max_length=180, pattern=SLUG_PATTERN)
    description: str = Field(min_length=10, max_length=8000)
    brand: str = Field(min_length=1, max_length=80)
    category_id: UUID
    status: str = "draft"
    is_featured: bool = False
    is_new_arrival: bool = False
    style: str | None = Field(default=None, max_length=40)
    color: str = Field(min_length=1, max_length=40)
    color_hex: str | None = Field(default=None, pattern=HEX_PATTERN)
    regular_price_paise: int = Field(ge=1, le=100_000_000)
    sale_price_paise: int | None = Field(default=None, ge=1, le=100_000_000)
    variants: list[AdminVariantWrite] = Field(min_length=1, max_length=30)

    @field_validator("name", "slug", "description", "brand", "color")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("style")
    @classmethod
    def strip_style(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        if value not in PRODUCT_WRITE_STATUSES:
            raise ValueError("Status must be draft or active.")
        return value


class AdminVariant(BaseModel):
    id: UUID
    sku: str
    size: str | None
    color: str | None
    color_hex: str | None
    price_paise: int
    compare_at_price_paise: int | None
    stock_quantity: int
    is_active: bool


class AdminProductImage(BaseModel):
    id: UUID
    url: str
    alt_text: str
    sort_order: int
    is_primary: bool
    color: str | None
    view_kind: str


class AdminProductListItem(BaseModel):
    id: UUID
    name: str
    slug: str
    brand: str
    status: str
    category_id: UUID
    category_name: str
    thumbnail_url: str | None
    regular_price_paise: int
    sale_price_paise: int | None
    total_stock: int
    is_featured: bool
    is_new_arrival: bool
    color: str | None


class AdminProductListResponse(BaseModel):
    items: list[AdminProductListItem]
    page: int
    page_size: int
    total: int


class AdminProductDetail(BaseModel):
    id: UUID
    name: str
    slug: str
    description: str
    brand: str
    status: str
    category_id: UUID
    category_name: str
    is_featured: bool
    is_new_arrival: bool
    style: str | None
    color: str | None
    color_hex: str | None
    regular_price_paise: int
    sale_price_paise: int | None
    variants: list[AdminVariant]
    images: list[AdminProductImage]


class ImageUpdate(BaseModel):
    alt_text: str | None = Field(default=None, min_length=3, max_length=160)
    is_primary: bool | None = None
    view_kind: str | None = None
    sort_order: int | None = Field(default=None, ge=0, le=100)

    @field_validator("alt_text")
    @classmethod
    def strip_alt(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("view_kind")
    @classmethod
    def validate_view(cls, value: str | None) -> str | None:
        if value is not None and value not in VIEW_KINDS:
            raise ValueError("Choose a valid image view.")
        return value


class ImageOrderUpdate(BaseModel):
    image_ids: list[UUID] = Field(min_length=1, max_length=12)


class InventoryItem(BaseModel):
    variant_id: UUID
    product_id: UUID
    product_name: str
    product_slug: str
    product_status: str
    thumbnail_url: str | None
    sku: str
    size: str | None
    color: str | None
    stock_quantity: int
    is_active: bool
    low_stock: bool
    stock_status: str


class InventoryListResponse(BaseModel):
    items: list[InventoryItem]
    page: int
    page_size: int
    total: int
    low_stock_threshold: int


class InventorySummary(BaseModel):
    total_variants: int
    in_stock_variants: int
    low_stock_variants: int
    out_of_stock_variants: int
    published_stock_units: int
    draft_stock_units: int
    archived_stock_units: int
    low_stock_threshold: int


class StockAdjustment(BaseModel):
    stock_quantity: int = Field(ge=0, le=1_000_000)
    reason: str
    note: str | None = Field(default=None, max_length=500)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        if value not in {"restock", "damaged", "correction"}:
            raise ValueError("Choose restock, damaged or correction.")
        return value

    @field_validator("note")
    @classmethod
    def strip_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


class InventorySettingsUpdate(BaseModel):
    low_stock_threshold: int = Field(ge=0, le=10_000)


class InventorySettings(BaseModel):
    low_stock_threshold: int


class InventoryMovementListResponse(BaseModel):
    items: list[InventoryMovementItem]
    page: int
    page_size: int
    total: int


class AdminCustomerListItem(BaseModel):
    id: UUID
    email: str
    full_name: str
    email_verified: bool
    is_active: bool
    created_at: datetime
    has_password: bool
    auth_providers: list[str]


class AdminCustomerListResponse(BaseModel):
    items: list[AdminCustomerListItem]
    page: int
    page_size: int
    total: int
    registered_customers: int
    verified_customers: int


class AdminCustomerDetail(AdminCustomerListItem):
    phone: str | None
    updated_at: datetime

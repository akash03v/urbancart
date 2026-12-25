from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


CUSTOMER_CANCEL_REASONS = {
    "changed_mind",
    "ordered_by_mistake",
    "found_better_price",
    "delivery_too_slow",
    "other",
}


class CancelOrderRequest(BaseModel):
    reason: str = Field(min_length=2, max_length=40)
    comments: str | None = Field(default=None, max_length=300)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in CUSTOMER_CANCEL_REASONS:
            raise ValueError("Choose a cancellation reason.")
        return cleaned

    @field_validator("comments")
    @classmethod
    def strip_comments(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def comments_required_for_other(self) -> "CancelOrderRequest":
        if self.reason == "other" and not self.comments:
            raise ValueError("Add comments when the reason is Other.")
        return self


class CheckoutRequest(BaseModel):
    address_id: UUID
    coupon_code: str | None = Field(default=None, max_length=40)
    notes: str | None = Field(default=None, max_length=300)
    expected_total_paise: int | None = Field(default=None, ge=0)
    payment_method: str = Field(default="razorpay", max_length=20)

    @field_validator("payment_method")
    @classmethod
    def validate_payment_method(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in {"razorpay", "cod"}:
            raise ValueError("Choose Online Payment or Cash on Delivery.")
        return cleaned

    @field_validator("coupon_code")
    @classmethod
    def normalize_coupon(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        return cleaned or None

    @field_validator("notes")
    @classmethod
    def strip_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ShippingAddressSnapshot(BaseModel):
    recipient_name: str
    phone: str
    line1: str
    line2: str | None
    landmark: str | None
    city: str
    state: str
    postal_code: str
    country: str


class OrderItemPublic(BaseModel):
    id: UUID
    product_id: UUID | None = None
    variant_id: UUID | None = None
    product_name: str
    product_slug: str
    variant_label: str
    size: str | None
    sku: str
    image_url: str | None
    unit_price_paise: int
    quantity: int
    line_total_paise: int


class OrderEventPublic(BaseModel):
    id: UUID
    from_status: str | None
    to_status: str
    note: str | None
    created_at: datetime


class PaymentPublic(BaseModel):
    provider: str
    status: str
    amount_paise: int
    amount_refunded_paise: int = 0
    currency: str
    is_test: bool
    method: str | None = None
    razorpay_order_id: str | None = None
    razorpay_payment_id: str | None = None
    razorpay_key_id: str | None = None
    failure_reason: str | None = None
    captured_at: datetime | None = None


class RefundPublic(BaseModel):
    id: UUID
    amount_paise: int
    status: str
    razorpay_refund_id: str | None = None
    reason: str | None = None
    display_status: str = "initiated"
    created_at: datetime


class PaymentAuditPublic(BaseModel):
    id: UUID
    action: str
    amount_paise: int | None = None
    note: str | None = None
    created_at: datetime


class OrderSummary(BaseModel):
    id: UUID
    order_number: str
    status: str
    payment_status: str
    fulfillment_status: str
    total_paise: int
    item_count: int
    is_test: bool
    payment_method: str = "razorpay"
    created_at: datetime
    placed_at: datetime | None
    preview_image_url: str | None = None
    preview_name: str | None = None
    razorpay_payment_id: str | None = None


class OrderListResponse(BaseModel):
    items: list[OrderSummary]
    page: int
    page_size: int
    total: int


class OrderDetail(BaseModel):
    id: UUID
    order_number: str
    status: str
    payment_status: str
    fulfillment_status: str
    subtotal_paise: int
    discount_paise: int
    shipping_paise: int
    total_paise: int
    coupon_code: str | None
    notes: str | None
    courier_name: str | None
    tracking_number: str | None
    is_test: bool
    payment_method: str = "razorpay"
    payment_due_on_delivery: bool = False
    can_collect_cod: bool = False
    can_cancel: bool
    reservation_expires_at: datetime | None
    placed_at: datetime | None
    cancelled_at: datetime | None
    cancellation_reason: str | None = None
    cancellation_comments: str | None = None
    cancel_refund_required: bool = False
    cancel_refund_amount_paise: int = 0
    refund_status: str = "none"
    created_at: datetime
    shipping_address: ShippingAddressSnapshot
    items: list[OrderItemPublic]
    events: list[OrderEventPublic]
    payment: PaymentPublic
    refunds: list[RefundPublic] = []
    payment_audit: list[PaymentAuditPublic] = []
    customer_name: str | None = None
    customer_email: str | None = None
    dev_payment_available: bool = False
    razorpay_ready: bool = False
    can_pay: bool = False
    can_retry_payment: bool = False
    refundable_amount_paise: int = 0
    review_eligibility: list[dict] = []
    return_eligibility: dict | None = None
    can_download_receipt: bool = True


class CheckoutPreviewItem(BaseModel):
    variant_id: UUID
    product_name: str
    product_slug: str
    variant_label: str
    size: str | None
    sku: str
    image_url: str | None
    unit_price_paise: int
    quantity: int
    line_total_paise: int
    available: bool
    stock_quantity: int


class CheckoutPreview(BaseModel):
    items: list[CheckoutPreviewItem]
    item_count: int
    subtotal_paise: int
    discount_paise: int
    shipping_paise: int
    total_paise: int
    coupon_code: str | None
    coupon_error: str | None
    shipping_fee_paise: int
    free_shipping_threshold_paise: int
    reservation_minutes: int
    addresses: list[dict]
    payment_ready: bool
    razorpay_ready: bool
    dev_payment_available: bool
    issues: list[str]


class AdminOrderListItem(BaseModel):
    id: UUID
    order_number: str
    customer_name: str
    customer_email: str
    status: str
    payment_status: str
    fulfillment_status: str
    total_paise: int
    is_test: bool
    payment_method: str = "razorpay"
    created_at: datetime
    razorpay_payment_id: str | None = None


class AdminOrderListResponse(BaseModel):
    items: list[AdminOrderListItem]
    page: int
    page_size: int
    total: int


class AdminFulfillmentUpdate(BaseModel):
    fulfillment_status: str
    courier_name: str | None = Field(default=None, max_length=80)
    tracking_number: str | None = Field(default=None, max_length=80)
    note: str | None = Field(default=None, max_length=200)

    @field_validator("fulfillment_status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in {"unfulfilled", "processing", "shipped", "delivered", "cancelled"}:
            raise ValueError("Choose a valid fulfillment status.")
        return cleaned

    @field_validator("courier_name", "tracking_number", "note")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class CodCollectionRequest(BaseModel):
    note: str | None = Field(default=None, max_length=200)

    @field_validator("note")
    @classmethod
    def strip_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class StoreSettingsPublic(BaseModel):
    shipping_fee_paise: int
    free_shipping_threshold_paise: int
    reservation_minutes: int
    low_stock_threshold: int
    returns_enabled: bool = True
    return_window_days: int = 7


class StorefrontSettingsPublic(BaseModel):
    shipping_fee_paise: int
    free_shipping_threshold_paise: int
    returns_enabled: bool
    return_window_days: int


class StoreSettingsUpdate(BaseModel):
    shipping_fee_paise: int | None = Field(default=None, ge=0, le=1_000_000)
    free_shipping_threshold_paise: int | None = Field(default=None, ge=0, le=10_000_000)
    reservation_minutes: int | None = Field(default=None, ge=5, le=1440)
    returns_enabled: bool | None = None
    return_window_days: int | None = Field(default=None, ge=1, le=90)

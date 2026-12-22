from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class PaymentStartResponse(BaseModel):
    order_number: str
    razorpay_order_id: str
    razorpay_key_id: str
    amount_paise: int
    currency: str
    name: str
    description: str
    prefill_name: str
    prefill_email: str
    prefill_contact: str
    is_test: bool
    reservation_expires_at: datetime | None


class PaymentVerifyRequest(BaseModel):
    order_number: str = Field(min_length=4, max_length=24)
    razorpay_order_id: str = Field(min_length=4, max_length=64)
    razorpay_payment_id: str = Field(min_length=4, max_length=64)
    razorpay_signature: str = Field(min_length=8, max_length=128)

    @field_validator("order_number", "razorpay_order_id", "razorpay_payment_id", "razorpay_signature")
    @classmethod
    def strip_values(cls, value: str) -> str:
        return value.strip()


class PaymentFailureRequest(BaseModel):
    order_number: str = Field(min_length=4, max_length=24)
    razorpay_order_id: str | None = Field(default=None, max_length=64)
    razorpay_payment_id: str | None = Field(default=None, max_length=64)
    reason: str | None = Field(default=None, max_length=200)


class RefundPublic(BaseModel):
    id: UUID
    amount_paise: int
    status: str
    razorpay_refund_id: str | None
    reason: str | None
    display_status: str = "initiated"
    created_at: datetime


class PaymentAuditPublic(BaseModel):
    id: UUID
    action: str
    amount_paise: int | None
    note: str | None
    created_at: datetime


class AdminRefundRequest(BaseModel):
    amount_paise: int | None = Field(default=None, gt=0)
    reason: str | None = Field(default=None, max_length=200)
    cancel_order: bool = False

    @field_validator("reason")
    @classmethod
    def strip_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

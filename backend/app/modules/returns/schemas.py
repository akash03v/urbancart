from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ReturnItemWrite(BaseModel):
    order_item_id: UUID
    quantity: int = Field(ge=1, le=20)


class ReturnRequestWrite(BaseModel):
    order_number: str = Field(min_length=4, max_length=24)
    reason: str
    comments: str | None = Field(default=None, max_length=300)
    items: list[ReturnItemWrite] = Field(min_length=1)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in {"changed_mind", "wrong_size", "damaged", "not_as_described", "other"}:
            raise ValueError("Choose a return reason.")
        return cleaned

    @field_validator("comments")
    @classmethod
    def strip_comments(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("order_number")
    @classmethod
    def strip_order(cls, value: str) -> str:
        return value.strip()


class ReturnAdminUpdate(BaseModel):
    action: str
    note: str | None = Field(default=None, max_length=300)

    @field_validator("action")
    @classmethod
    def validate_action(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in {"approve", "reject", "inspect", "complete"}:
            raise ValueError("Choose approve, reject, inspect or complete.")
        return cleaned


class ReturnItemPublic(BaseModel):
    order_item_id: UUID
    product_name: str
    variant_label: str
    quantity: int
    refund_paise: int


class ReturnAuditPublic(BaseModel):
    action: str
    note: str | None
    created_at: datetime


class ReturnRequestPublic(BaseModel):
    id: UUID
    order_number: str
    status: str
    reason: str
    comments: str | None
    admin_note: str | None
    refund_amount_paise: int
    payment_method: str
    inventory_restored: bool
    created_at: datetime
    updated_at: datetime
    items: list[ReturnItemPublic]
    audit: list[ReturnAuditPublic] = []
    customer_name: str | None = None
    customer_email: str | None = None


class ReturnListResponse(BaseModel):
    items: list[ReturnRequestPublic]
    page: int
    page_size: int
    total: int

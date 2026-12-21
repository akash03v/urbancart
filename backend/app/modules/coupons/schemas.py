from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class CouponValidateRequest(BaseModel):
    code: str = Field(min_length=1, max_length=40)

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()


class CouponPreview(BaseModel):
    code: str
    discount_paise: int
    subtotal_paise: int
    total_paise: int
    description: str | None = None


class CouponWrite(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    description: str | None = Field(default=None, max_length=200)
    discount_type: str
    percent_off: int | None = Field(default=None, ge=1, le=100)
    amount_off_paise: int | None = Field(default=None, ge=1)
    max_discount_paise: int | None = Field(default=None, ge=1)
    min_order_paise: int = Field(default=0, ge=0)
    starts_at: datetime
    ends_at: datetime
    usage_limit: int | None = Field(default=None, ge=1)
    per_user_limit: int = Field(default=1, ge=1)
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("discount_type")
    @classmethod
    def validate_type(cls, value: str) -> str:
        if value not in {"percent", "fixed_paise"}:
            raise ValueError("discount_type must be percent or fixed_paise")
        return value


class CouponUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=2, max_length=40)
    description: str | None = Field(default=None, max_length=200)
    discount_type: str | None = None
    percent_off: int | None = Field(default=None, ge=1, le=100)
    amount_off_paise: int | None = Field(default=None, ge=1)
    max_discount_paise: int | None = Field(default=None, ge=1)
    min_order_paise: int | None = Field(default=None, ge=0)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    usage_limit: int | None = Field(default=None, ge=1)
    per_user_limit: int | None = Field(default=None, ge=1)
    is_active: bool | None = None

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return value.strip().upper()

    @field_validator("discount_type")
    @classmethod
    def validate_type(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if value not in {"percent", "fixed_paise"}:
            raise ValueError("discount_type must be percent or fixed_paise")
        return value


class CouponAdmin(BaseModel):
    id: UUID
    code: str
    description: str | None
    discount_type: str
    percent_off: int | None
    amount_off_paise: int | None
    max_discount_paise: int | None
    min_order_paise: int
    starts_at: datetime
    ends_at: datetime
    usage_limit: int | None
    per_user_limit: int
    times_used: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CouponListResponse(BaseModel):
    items: list[CouponAdmin]
    page: int
    page_size: int
    total: int

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ReviewWrite(BaseModel):
    order_id: UUID
    rating: int = Field(ge=1, le=5)
    title: str | None = Field(default=None, max_length=120)
    body: str = Field(min_length=10, max_length=2000)

    @field_validator("title", "body")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ReviewUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    title: str | None = Field(default=None, max_length=120)
    body: str | None = Field(default=None, min_length=10, max_length=2000)

    @field_validator("title", "body")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ReviewPublic(BaseModel):
    id: UUID
    product_id: UUID
    product_slug: str
    product_name: str
    order_id: UUID
    rating: int
    title: str | None
    body: str
    author_name: str
    verified_purchase: bool = True
    is_visible: bool
    created_at: datetime
    updated_at: datetime
    mine: bool = False


class ReviewListResponse(BaseModel):
    items: list[ReviewPublic]
    page: int
    page_size: int
    total: int
    average_rating: float
    rating_count: int
    distribution: dict[str, int]


class ReviewEligibility(BaseModel):
    product_id: UUID
    product_slug: str
    order_id: UUID
    can_review: bool
    existing_review_id: UUID | None = None


class AdminReviewUpdate(BaseModel):
    is_visible: bool

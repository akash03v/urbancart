import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

PIN_PATTERN = re.compile(r"^[1-9][0-9]{5}$")
PHONE_PATTERN = re.compile(r"^[6-9][0-9]{9}$")
LABELS = {"home", "work", "other"}


def normalize_indian_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("0091") and len(digits) == 14:
        digits = digits[4:]
    elif digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    if not PHONE_PATTERN.fullmatch(digits):
        raise ValueError("Enter a valid 10-digit Indian mobile number.")
    return digits


def normalize_pin(value: str) -> str:
    digits = re.sub(r"\D", "", value or "")
    if not PIN_PATTERN.fullmatch(digits):
        raise ValueError("Enter a valid 6-digit Indian PIN code.")
    return digits


def _strip_text(value: object) -> object:
    if isinstance(value, str):
        return value.strip()
    return value


class AddressWrite(BaseModel):
    label: str = "home"
    recipient_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=10, max_length=20)
    line1: str = Field(min_length=3, max_length=200)
    line2: str | None = Field(default=None, max_length=200)
    landmark: str | None = Field(default=None, max_length=120)
    city: str = Field(min_length=2, max_length=80)
    state: str = Field(min_length=2, max_length=80)
    postal_code: str = Field(min_length=6, max_length=12)
    country: str = "IN"
    is_default: bool = False

    @field_validator("label", mode="before")
    @classmethod
    def validate_label(cls, value: object) -> str:
        cleaned = str(value or "").strip().lower()
        if cleaned not in LABELS:
            raise ValueError("Choose Home, Work or Other.")
        return cleaned

    @field_validator("recipient_name", "line1", "city", "state", "country", mode="before")
    @classmethod
    def strip_required(cls, value: object) -> object:
        return _strip_text(value)

    @field_validator("line2", "landmark", mode="before")
    @classmethod
    def strip_optional(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    @field_validator("phone", "postal_code", mode="before")
    @classmethod
    def normalize_contact_fields(cls, value: object, info) -> object:
        if value is None:
            return value
        text = str(value)
        if info.field_name == "phone":
            return normalize_indian_phone(text)
        return normalize_pin(text)

    @field_validator("country")
    @classmethod
    def validate_country(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if cleaned in {"INDIA", "IND"}:
            cleaned = "IN"
        if cleaned != "IN":
            raise ValueError("UrbanCart currently delivers within India only.")
        return cleaned


class AddressUpdate(BaseModel):
    label: str | None = None
    recipient_name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, min_length=10, max_length=20)
    line1: str | None = Field(default=None, min_length=3, max_length=200)
    line2: str | None = Field(default=None, max_length=200)
    landmark: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, min_length=2, max_length=80)
    state: str | None = Field(default=None, min_length=2, max_length=80)
    postal_code: str | None = Field(default=None, min_length=6, max_length=12)
    country: str | None = None
    is_default: bool | None = None

    @field_validator("label", mode="before")
    @classmethod
    def validate_label(cls, value: object) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip().lower()
        if cleaned not in LABELS:
            raise ValueError("Choose Home, Work or Other.")
        return cleaned

    @field_validator("recipient_name", "line1", "city", "state", "country", mode="before")
    @classmethod
    def strip_required(cls, value: object) -> object:
        if value is None:
            return None
        return _strip_text(value)

    @field_validator("line2", "landmark", mode="before")
    @classmethod
    def strip_optional(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    @field_validator("phone", "postal_code", mode="before")
    @classmethod
    def normalize_contact_fields(cls, value: object, info) -> object:
        if value is None:
            return None
        text = str(value)
        if info.field_name == "phone":
            return normalize_indian_phone(text)
        return normalize_pin(text)

    @field_validator("country")
    @classmethod
    def validate_country(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        if cleaned in {"INDIA", "IND"}:
            cleaned = "IN"
        if cleaned != "IN":
            raise ValueError("UrbanCart currently delivers within India only.")
        return cleaned


class AddressPublic(BaseModel):
    id: UUID
    label: str
    recipient_name: str
    phone: str
    line1: str
    line2: str | None
    landmark: str | None
    city: str
    state: str
    postal_code: str
    country: str
    is_default: bool
    created_at: datetime
    updated_at: datetime


class AddressListResponse(BaseModel):
    items: list[AddressPublic]

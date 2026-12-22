from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.errors import error_body
from app.core.config import get_settings
from app.modules.catalog.models import ProductVariant
from app.modules.inventory.models import InventoryMovement, StoreSettings

ADJUSTMENT_REASONS = {"restock", "damaged", "correction"}


def _error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def get_store_settings(db: Session) -> StoreSettings:
    settings_row = db.get(StoreSettings, 1)
    if settings_row is None:
        settings_row = StoreSettings(id=1, low_stock_threshold=get_settings().low_stock_threshold)
        db.add(settings_row)
        db.flush()
    return settings_row


def get_low_stock_threshold(db: Session) -> int:
    settings_row = db.get(StoreSettings, 1)
    if settings_row is not None:
        return settings_row.low_stock_threshold
    return get_settings().low_stock_threshold


def calculate_shipping_paise(db: Session, merchandise_paise: int) -> int:
    if merchandise_paise <= 0:
        return 0
    settings_row = get_store_settings(db)
    if merchandise_paise >= settings_row.free_shipping_threshold_paise:
        return 0
    return int(settings_row.shipping_fee_paise)


def update_low_stock_threshold(db: Session, threshold: int) -> int:
    if threshold < 0 or threshold > 10_000:
        raise _error(status.HTTP_400_BAD_REQUEST, "INVALID_THRESHOLD", "Low-stock threshold must be between 0 and 10000.")
    settings_row = db.get(StoreSettings, 1)
    if settings_row is None:
        settings_row = StoreSettings(id=1, low_stock_threshold=threshold)
        db.add(settings_row)
    else:
        settings_row.low_stock_threshold = threshold
    db.commit()
    db.refresh(settings_row)
    return settings_row.low_stock_threshold


def record_stock_movement(
    db: Session,
    variant: ProductVariant,
    *,
    quantity_before: int,
    quantity_after: int,
    reason: str,
    admin_user_id: UUID | None,
    note: str | None = None,
) -> None:
    if quantity_after < 0:
        raise _error(status.HTTP_400_BAD_REQUEST, "NEGATIVE_STOCK", "Stock cannot be negative.")
    if quantity_before == quantity_after:
        return
    db.add(
        InventoryMovement(
            variant_id=variant.id,
            product_id=variant.product_id,
            admin_user_id=admin_user_id,
            reason=reason,
            quantity_before=quantity_before,
            quantity_after=quantity_after,
            quantity_delta=quantity_after - quantity_before,
            note=note.strip() if note and note.strip() else None,
        )
    )


def set_variant_stock(
    db: Session,
    variant_id: UUID,
    *,
    stock_quantity: int,
    reason: str,
    admin_user_id: UUID | None,
    note: str | None = None,
    commit: bool = True,
) -> ProductVariant:
    """Set a variant quantity under a row lock.

    Future order processing can call this with commit=False and deduct stock
    inside the order transaction. This milestone does not create orders or
    deduct stock for orders that do not exist yet.
    """
    if reason not in ADJUSTMENT_REASONS:
        raise _error(status.HTTP_400_BAD_REQUEST, "INVALID_REASON", "Choose restock, damaged or correction.")
    if stock_quantity < 0:
        raise _error(status.HTTP_400_BAD_REQUEST, "NEGATIVE_STOCK", "Stock cannot be negative.")

    variant = db.scalar(select(ProductVariant).where(ProductVariant.id == variant_id).with_for_update())
    if variant is None:
        raise _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Variant not found.")

    previous = variant.stock_quantity
    if previous == stock_quantity:
        raise _error(status.HTTP_400_BAD_REQUEST, "STOCK_UNCHANGED", "Enter a different stock quantity.")
    if reason == "restock" and stock_quantity < previous:
        raise _error(status.HTTP_400_BAD_REQUEST, "INVALID_ADJUSTMENT", "Restock must increase the quantity.")
    if reason == "damaged" and stock_quantity > previous:
        raise _error(status.HTTP_400_BAD_REQUEST, "INVALID_ADJUSTMENT", "Damaged stock must decrease the quantity.")
    if stock_quantity < (variant.reserved_quantity or 0):
        raise _error(
            status.HTTP_400_BAD_REQUEST,
            "STOCK_RESERVED",
            "Stock cannot be reduced below the quantity reserved for unpaid or open orders.",
        )

    variant.stock_quantity = stock_quantity
    record_stock_movement(
        db,
        variant,
        quantity_before=previous,
        quantity_after=stock_quantity,
        reason=reason,
        admin_user_id=admin_user_id,
        note=note,
    )
    if commit:
        db.commit()
        db.refresh(variant)
    else:
        db.flush()
    return variant

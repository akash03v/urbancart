import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class StoreSettings(Base):
    __tablename__ = "store_settings"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_store_settings_singleton"),
        CheckConstraint("low_stock_threshold >= 0", name="ck_store_settings_low_stock_threshold"),
        CheckConstraint("shipping_fee_paise >= 0", name="ck_store_settings_shipping_fee"),
        CheckConstraint("free_shipping_threshold_paise >= 0", name="ck_store_settings_free_shipping"),
        CheckConstraint("reservation_minutes >= 5 AND reservation_minutes <= 1440", name="ck_store_settings_reservation_minutes"),
        CheckConstraint("return_window_days >= 1 AND return_window_days <= 90", name="ck_store_settings_return_window_days"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    low_stock_threshold: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    shipping_fee_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=9900)
    free_shipping_threshold_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=299900)
    reservation_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    returns_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    return_window_days: Mapped[int] = mapped_column(Integer, nullable=False, default=7)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    __table_args__ = (
        CheckConstraint(
            "reason IN ('restock', 'damaged', 'correction', 'sale', 'cancellation', 'return')",
            name="ck_inventory_movements_reason",
        ),
        CheckConstraint("quantity_before >= 0", name="ck_inventory_movements_quantity_before"),
        CheckConstraint("quantity_after >= 0", name="ck_inventory_movements_quantity_after"),
        Index("ix_inventory_movements_variant_id", "variant_id"),
        Index("ix_inventory_movements_product_id", "product_id"),
        Index("ix_inventory_movements_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    variant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("product_variants.id", ondelete="RESTRICT"),
        nullable=False,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
    )
    admin_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reason: Mapped[str] = mapped_column(String(20), nullable=False)
    quantity_before: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_after: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    variant = relationship("ProductVariant")
    product = relationship("Product")
    admin_user = relationship("User")

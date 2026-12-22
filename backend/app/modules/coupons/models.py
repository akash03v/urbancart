import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Coupon(Base):
    __tablename__ = "coupons"
    __table_args__ = (
        UniqueConstraint("code", name="uq_coupons_code"),
        CheckConstraint("discount_type IN ('percent', 'fixed_paise')", name="ck_coupons_discount_type"),
        CheckConstraint(
            "(discount_type = 'percent' AND percent_off IS NOT NULL AND amount_off_paise IS NULL) OR "
            "(discount_type = 'fixed_paise' AND amount_off_paise IS NOT NULL AND percent_off IS NULL)",
            name="ck_coupons_discount_fields",
        ),
        CheckConstraint("percent_off IS NULL OR (percent_off >= 1 AND percent_off <= 100)", name="ck_coupons_percent_off"),
        CheckConstraint("amount_off_paise IS NULL OR amount_off_paise > 0", name="ck_coupons_amount_off"),
        CheckConstraint("max_discount_paise IS NULL OR max_discount_paise > 0", name="ck_coupons_max_discount"),
        CheckConstraint("min_order_paise >= 0", name="ck_coupons_min_order"),
        CheckConstraint("ends_at > starts_at", name="ck_coupons_window"),
        CheckConstraint("usage_limit IS NULL OR usage_limit >= 1", name="ck_coupons_usage_limit"),
        CheckConstraint("per_user_limit >= 1", name="ck_coupons_per_user_limit"),
        CheckConstraint("times_used >= 0", name="ck_coupons_times_used"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    discount_type: Mapped[str] = mapped_column(String(20), nullable=False)
    percent_off: Mapped[int | None] = mapped_column(Integer, nullable=True)
    amount_off_paise: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    max_discount_paise: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    min_order_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    usage_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    per_user_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    times_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class CouponRedemption(Base):
    __tablename__ = "coupon_redemptions"
    __table_args__ = (
        UniqueConstraint("order_id", name="uq_coupon_redemptions_order_id"),
        CheckConstraint("status IN ('reserved', 'redeemed', 'released')", name="ck_coupon_redemptions_status"),
        CheckConstraint("discount_paise >= 0", name="ck_coupon_redemptions_discount"),
        Index("ix_coupon_redemptions_coupon_user", "coupon_id", "user_id"),
        Index("ix_coupon_redemptions_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    coupon_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("coupons.id", ondelete="RESTRICT"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
    )
    discount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="reserved")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    coupon = relationship("Coupon")

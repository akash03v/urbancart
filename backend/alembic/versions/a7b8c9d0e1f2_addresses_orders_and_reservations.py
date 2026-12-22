"""addresses, orders, reservations and store shipping

Revision ID: a7b8c9d0e1f2
Revises: f6a7b8c9d0e1
Create Date: 2026-12-22 14:30:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, Sequence[str], None] = "f6a7b8c9d0e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "product_variants",
        sa.Column("reserved_quantity", sa.Integer(), server_default="0", nullable=False),
    )
    op.create_check_constraint(
        "ck_product_variants_reserved_quantity",
        "product_variants",
        "reserved_quantity >= 0",
    )
    op.create_check_constraint(
        "ck_product_variants_reserved_lte_stock",
        "product_variants",
        "reserved_quantity <= stock_quantity",
    )

    op.add_column(
        "store_settings",
        sa.Column("shipping_fee_paise", sa.BigInteger(), server_default="9900", nullable=False),
    )
    op.add_column(
        "store_settings",
        sa.Column("free_shipping_threshold_paise", sa.BigInteger(), server_default="299900", nullable=False),
    )
    op.add_column(
        "store_settings",
        sa.Column("reservation_minutes", sa.Integer(), server_default="30", nullable=False),
    )
    op.create_check_constraint("ck_store_settings_shipping_fee", "store_settings", "shipping_fee_paise >= 0")
    op.create_check_constraint(
        "ck_store_settings_free_shipping",
        "store_settings",
        "free_shipping_threshold_paise >= 0",
    )
    op.create_check_constraint(
        "ck_store_settings_reservation_minutes",
        "store_settings",
        "reservation_minutes >= 5 AND reservation_minutes <= 1440",
    )

    op.drop_constraint("ck_inventory_movements_reason", "inventory_movements", type_="check")
    op.create_check_constraint(
        "ck_inventory_movements_reason",
        "inventory_movements",
        "reason IN ('restock', 'damaged', 'correction', 'sale', 'cancellation')",
    )

    op.execute("CREATE SEQUENCE IF NOT EXISTS order_number_seq START WITH 1")

    op.create_table(
        "addresses",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("label", sa.String(length=20), nullable=False),
        sa.Column("recipient_name", sa.String(length=120), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("line1", sa.String(length=200), nullable=False),
        sa.Column("line2", sa.String(length=200), nullable=True),
        sa.Column("landmark", sa.String(length=120), nullable=True),
        sa.Column("city", sa.String(length=80), nullable=False),
        sa.Column("state", sa.String(length=80), nullable=False),
        sa.Column("postal_code", sa.String(length=12), nullable=False),
        sa.Column("country", sa.String(length=2), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("label IN ('home', 'work', 'other')", name="ck_addresses_label"),
        sa.CheckConstraint("country = 'IN'", name="ck_addresses_country"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_addresses_user_id", "addresses", ["user_id"])
    op.create_index(
        "uq_addresses_one_default",
        "addresses",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("is_default = true"),
    )

    op.create_table(
        "orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_number", sa.String(length=24), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("payment_status", sa.String(length=20), nullable=False),
        sa.Column("fulfillment_status", sa.String(length=20), nullable=False),
        sa.Column("subtotal_paise", sa.BigInteger(), nullable=False),
        sa.Column("discount_paise", sa.BigInteger(), nullable=False),
        sa.Column("shipping_paise", sa.BigInteger(), nullable=False),
        sa.Column("total_paise", sa.BigInteger(), nullable=False),
        sa.Column("coupon_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("coupon_code", sa.String(length=40), nullable=True),
        sa.Column("shipping_recipient_name", sa.String(length=120), nullable=False),
        sa.Column("shipping_phone", sa.String(length=20), nullable=False),
        sa.Column("shipping_line1", sa.String(length=200), nullable=False),
        sa.Column("shipping_line2", sa.String(length=200), nullable=True),
        sa.Column("shipping_landmark", sa.String(length=120), nullable=True),
        sa.Column("shipping_city", sa.String(length=80), nullable=False),
        sa.Column("shipping_state", sa.String(length=80), nullable=False),
        sa.Column("shipping_postal_code", sa.String(length=12), nullable=False),
        sa.Column("shipping_country", sa.String(length=2), nullable=False),
        sa.Column("notes", sa.String(length=300), nullable=True),
        sa.Column("courier_name", sa.String(length=80), nullable=True),
        sa.Column("tracking_number", sa.String(length=80), nullable=True),
        sa.Column("is_test", sa.Boolean(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=80), nullable=True),
        sa.Column("reservation_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("placed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending_payment', 'confirmed', 'processing', 'shipped', 'delivered', 'cancelled')",
            name="ck_orders_status",
        ),
        sa.CheckConstraint("payment_status IN ('pending', 'paid', 'failed')", name="ck_orders_payment_status"),
        sa.CheckConstraint(
            "fulfillment_status IN ('unfulfilled', 'processing', 'shipped', 'delivered', 'cancelled')",
            name="ck_orders_fulfillment_status",
        ),
        sa.CheckConstraint("subtotal_paise >= 0", name="ck_orders_subtotal"),
        sa.CheckConstraint("discount_paise >= 0", name="ck_orders_discount"),
        sa.CheckConstraint("shipping_paise >= 0", name="ck_orders_shipping"),
        sa.CheckConstraint("total_paise >= 0", name="ck_orders_total"),
        sa.CheckConstraint(
            "total_paise = subtotal_paise - discount_paise + shipping_paise",
            name="ck_orders_total_formula",
        ),
        sa.ForeignKeyConstraint(["coupon_id"], ["coupons.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_number", name="uq_orders_order_number"),
    )
    op.create_index("ix_orders_user_created", "orders", ["user_id", "created_at"])
    op.create_index("ix_orders_status_created", "orders", ["status", "created_at"])
    op.create_index("ix_orders_payment_status", "orders", ["payment_status"])
    op.create_index(
        "uq_orders_user_idempotency",
        "orders",
        ["user_id", "idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )

    op.create_table(
        "order_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("variant_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("product_name", sa.String(length=160), nullable=False),
        sa.Column("product_slug", sa.String(length=180), nullable=False),
        sa.Column("variant_label", sa.String(length=80), nullable=False),
        sa.Column("size", sa.String(length=40), nullable=True),
        sa.Column("sku", sa.String(length=64), nullable=False),
        sa.Column("image_url", sa.String(length=500), nullable=True),
        sa.Column("unit_price_paise", sa.BigInteger(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("line_total_paise", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("unit_price_paise >= 0", name="ck_order_items_unit_price"),
        sa.CheckConstraint("quantity >= 1", name="ck_order_items_quantity"),
        sa.CheckConstraint("line_total_paise >= 0", name="ck_order_items_line_total"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"])
    op.create_index("ix_order_items_variant_id", "order_items", ["variant_id"])

    op.create_table(
        "order_status_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("from_status", sa.String(length=30), nullable=True),
        sa.Column("to_status", sa.String(length=30), nullable=False),
        sa.Column("note", sa.String(length=200), nullable=True),
        sa.Column("changed_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["changed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_order_status_events_order_id", "order_status_events", ["order_id"])

    op.create_table(
        "payments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("razorpay_order_id", sa.String(length=64), nullable=True),
        sa.Column("razorpay_payment_id", sa.String(length=64), nullable=True),
        sa.Column("razorpay_signature", sa.String(length=128), nullable=True),
        sa.Column("failure_reason", sa.String(length=200), nullable=True),
        sa.Column("is_test", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("status IN ('created', 'captured', 'failed')", name="ck_payments_status"),
        sa.CheckConstraint("amount_paise >= 0", name="ck_payments_amount"),
        sa.CheckConstraint("provider IN ('razorpay', 'dev_test')", name="ck_payments_provider"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("razorpay_order_id"),
        sa.UniqueConstraint("razorpay_payment_id"),
    )
    op.create_index("ix_payments_order_id", "payments", ["order_id"])
    op.create_index(
        "uq_payments_one_captured",
        "payments",
        ["order_id"],
        unique=True,
        postgresql_where=sa.text("status = 'captured'"),
    )

    op.create_table(
        "inventory_reservations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("variant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("quantity >= 1", name="ck_inventory_reservations_quantity"),
        sa.CheckConstraint("status IN ('active', 'consumed', 'released')", name="ck_inventory_reservations_status"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_inventory_reservations_order_id", "inventory_reservations", ["order_id"])
    op.create_index("ix_inventory_reservations_variant_id", "inventory_reservations", ["variant_id"])
    op.create_index("ix_inventory_reservations_expires_at", "inventory_reservations", ["expires_at"])

    op.create_table(
        "coupon_redemptions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("coupon_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("discount_paise", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("status IN ('reserved', 'redeemed', 'released')", name="ck_coupon_redemptions_status"),
        sa.CheckConstraint("discount_paise >= 0", name="ck_coupon_redemptions_discount"),
        sa.ForeignKeyConstraint(["coupon_id"], ["coupons.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_id", name="uq_coupon_redemptions_order_id"),
    )
    op.create_index("ix_coupon_redemptions_coupon_user", "coupon_redemptions", ["coupon_id", "user_id"])
    op.create_index("ix_coupon_redemptions_status", "coupon_redemptions", ["status"])


def downgrade() -> None:
    op.drop_table("coupon_redemptions")
    op.drop_table("inventory_reservations")
    op.drop_index("uq_payments_one_captured", table_name="payments")
    op.drop_table("payments")
    op.drop_table("order_status_events")
    op.drop_table("order_items")
    op.drop_index("uq_orders_user_idempotency", table_name="orders")
    op.drop_table("orders")
    op.drop_index("uq_addresses_one_default", table_name="addresses")
    op.drop_table("addresses")
    op.execute("DROP SEQUENCE IF EXISTS order_number_seq")
    op.drop_constraint("ck_inventory_movements_reason", "inventory_movements", type_="check")
    op.create_check_constraint(
        "ck_inventory_movements_reason",
        "inventory_movements",
        "reason IN ('restock', 'damaged', 'correction')",
    )
    op.drop_constraint("ck_store_settings_reservation_minutes", "store_settings", type_="check")
    op.drop_constraint("ck_store_settings_free_shipping", "store_settings", type_="check")
    op.drop_constraint("ck_store_settings_shipping_fee", "store_settings", type_="check")
    op.drop_column("store_settings", "reservation_minutes")
    op.drop_column("store_settings", "free_shipping_threshold_paise")
    op.drop_column("store_settings", "shipping_fee_paise")
    op.drop_constraint("ck_product_variants_reserved_lte_stock", "product_variants", type_="check")
    op.drop_constraint("ck_product_variants_reserved_quantity", "product_variants", type_="check")
    op.drop_column("product_variants", "reserved_quantity")

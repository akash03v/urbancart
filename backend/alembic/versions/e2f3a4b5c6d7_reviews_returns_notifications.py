"""reviews, returns, notifications and return settings

Revision ID: e2f3a4b5c6d7
Revises: d0e1f2a3b4c5
Create Date: 2026-12-23 01:10:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e2f3a4b5c6d7"
down_revision: Union[str, Sequence[str], None] = "d0e1f2a3b4c5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("store_settings", sa.Column("returns_enabled", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("store_settings", sa.Column("return_window_days", sa.Integer(), nullable=False, server_default="7"))
    op.create_check_constraint(
        "ck_store_settings_return_window_days",
        "store_settings",
        "return_window_days >= 1 AND return_window_days <= 90",
    )

    op.drop_constraint("ck_inventory_movements_reason", "inventory_movements", type_="check")
    op.create_check_constraint(
        "ck_inventory_movements_reason",
        "inventory_movements",
        "reason IN ('restock', 'damaged', 'correction', 'sale', 'cancellation', 'return')",
    )

    op.create_table(
        "reviews",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("is_visible", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="ck_reviews_rating"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "product_id", name="uq_reviews_user_product"),
    )
    op.create_index("ix_reviews_product_visible", "reviews", ["product_id", "is_visible"])

    op.create_table(
        "return_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("reason", sa.String(length=40), nullable=False),
        sa.Column("comments", sa.String(length=300), nullable=True),
        sa.Column("admin_note", sa.String(length=300), nullable=True),
        sa.Column("refund_amount_paise", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("inventory_restored", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("refund_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "status IN ('requested', 'approved', 'rejected', 'inspecting', 'completed')",
            name="ck_return_requests_status",
        ),
        sa.CheckConstraint(
            "reason IN ('changed_mind', 'wrong_size', 'damaged', 'not_as_described', 'other')",
            name="ck_return_requests_reason",
        ),
        sa.CheckConstraint("refund_amount_paise >= 0", name="ck_return_requests_refund_amount"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["refund_id"], ["payment_refunds.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_return_requests_order_id", "return_requests", ["order_id"])
    op.create_index("ix_return_requests_user_created", "return_requests", ["user_id", "created_at"])

    op.create_table(
        "return_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("return_request_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_item_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("refund_paise", sa.BigInteger(), nullable=False),
        sa.CheckConstraint("quantity >= 1", name="ck_return_items_quantity"),
        sa.CheckConstraint("refund_paise >= 0", name="ck_return_items_refund"),
        sa.ForeignKeyConstraint(["order_item_id"], ["order_items.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["return_request_id"], ["return_requests.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("return_request_id", "order_item_id", name="uq_return_items_request_order_item"),
    )

    op.create_table(
        "return_audit_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("return_request_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=40), nullable=False),
        sa.Column("note", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["return_request_id"], ["return_requests.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_return_audit_events_request", "return_audit_events", ["return_request_id"])

    op.create_table(
        "notification_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_key", sa.String(length=120), nullable=False),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("recipient", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("provider_accepted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("error_message", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'accepted_by_provider', 'failed', 'skipped')",
            name="ck_notification_events_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_key", name="uq_notification_events_event_key"),
    )


def downgrade() -> None:
    op.drop_table("notification_events")
    op.drop_index("ix_return_audit_events_request", table_name="return_audit_events")
    op.drop_table("return_audit_events")
    op.drop_table("return_items")
    op.drop_index("ix_return_requests_user_created", table_name="return_requests")
    op.drop_index("ix_return_requests_order_id", table_name="return_requests")
    op.drop_table("return_requests")
    op.drop_index("ix_reviews_product_visible", table_name="reviews")
    op.drop_table("reviews")
    op.drop_constraint("ck_inventory_movements_reason", "inventory_movements", type_="check")
    op.create_check_constraint(
        "ck_inventory_movements_reason",
        "inventory_movements",
        "reason IN ('restock', 'damaged', 'correction', 'sale', 'cancellation')",
    )
    op.drop_constraint("ck_store_settings_return_window_days", "store_settings", type_="check")
    op.drop_column("store_settings", "return_window_days")
    op.drop_column("store_settings", "returns_enabled")

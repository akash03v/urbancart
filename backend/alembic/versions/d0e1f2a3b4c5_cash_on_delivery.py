"""cash on delivery payment method

Revision ID: d0e1f2a3b4c5
Revises: c9d0e1f2a3b4
Create Date: 2026-12-23 00:50:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d0e1f2a3b4c5"
down_revision: Union[str, Sequence[str], None] = "c9d0e1f2a3b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "orders",
        sa.Column("payment_method", sa.String(length=20), nullable=False, server_default="razorpay"),
    )
    op.create_check_constraint(
        "ck_orders_payment_method",
        "orders",
        "payment_method IN ('razorpay', 'cod')",
    )
    op.drop_constraint("ck_payments_provider", "payments", type_="check")
    op.create_check_constraint(
        "ck_payments_provider",
        "payments",
        "provider IN ('razorpay', 'dev_test', 'cod')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_payments_provider", "payments", type_="check")
    op.create_check_constraint(
        "ck_payments_provider",
        "payments",
        "provider IN ('razorpay', 'dev_test')",
    )
    op.drop_constraint("ck_orders_payment_method", "orders", type_="check")
    op.drop_column("orders", "payment_method")

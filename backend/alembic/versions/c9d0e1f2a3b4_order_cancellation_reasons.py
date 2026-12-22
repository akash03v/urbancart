"""order cancellation reason and comments

Revision ID: c9d0e1f2a3b4
Revises: b8c9d0e1f2a3
Create Date: 2026-12-23 00:35:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c9d0e1f2a3b4"
down_revision: Union[str, Sequence[str], None] = "b8c9d0e1f2a3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("orders", sa.Column("cancellation_reason", sa.String(length=40), nullable=True))
    op.add_column("orders", sa.Column("cancellation_comments", sa.String(length=300), nullable=True))
    op.create_check_constraint(
        "ck_orders_cancellation_reason",
        "orders",
        "cancellation_reason IS NULL OR cancellation_reason IN ("
        "'changed_mind', 'ordered_by_mistake', 'found_better_price', "
        "'delivery_too_slow', 'other', 'administrator', 'reservation_expired')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_orders_cancellation_reason", "orders", type_="check")
    op.drop_column("orders", "cancellation_comments")
    op.drop_column("orders", "cancellation_reason")

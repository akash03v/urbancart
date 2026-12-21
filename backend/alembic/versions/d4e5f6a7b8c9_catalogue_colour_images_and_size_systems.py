"""catalogue colour images and size systems

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-12-22 00:20:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "categories",
        sa.Column("size_system", sa.String(length=20), nullable=False, server_default="clothing"),
    )
    op.create_check_constraint(
        "ck_categories_size_system",
        "categories",
        "size_system IN ('clothing', 'waist', 'footwear', 'belt', 'one_size')",
    )

    op.add_column("products", sa.Column("style", sa.String(length=40), nullable=True))
    op.create_index("ix_products_style", "products", ["style"])

    op.add_column("product_images", sa.Column("color", sa.String(length=40), nullable=True))
    op.add_column(
        "product_images",
        sa.Column("view_kind", sa.String(length=20), nullable=False, server_default="front"),
    )
    op.create_check_constraint(
        "ck_product_images_view_kind",
        "product_images",
        "view_kind IN ('front', 'detail', 'angle', 'worn')",
    )
    op.create_index("ix_product_images_color", "product_images", ["color"])

    op.add_column("product_variants", sa.Column("color_hex", sa.String(length=7), nullable=True))


def downgrade() -> None:
    op.drop_column("product_variants", "color_hex")
    op.drop_index("ix_product_images_color", table_name="product_images")
    op.drop_constraint("ck_product_images_view_kind", "product_images", type_="check")
    op.drop_column("product_images", "view_kind")
    op.drop_column("product_images", "color")
    op.drop_index("ix_products_style", table_name="products")
    op.drop_column("products", "style")
    op.drop_constraint("ck_categories_size_system", "categories", type_="check")
    op.drop_column("categories", "size_system")

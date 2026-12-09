"""Drop package unit from producer product prices.

The price list is keyed by producer + product only; packages are priced separately.

Revision ID: 0028_drop_price_unit
Revises: 0027_package_type_components
Create Date: 2026-12-03 00:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "0028_drop_price_unit"
down_revision = "0027_package_type_components"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("producer_product_prices", "unit")


def downgrade() -> None:
    op.add_column(
        "producer_product_prices",
        sa.Column("unit", sa.String(length=50), nullable=False, server_default="caixa"),
    )

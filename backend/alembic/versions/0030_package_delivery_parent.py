"""Link component package deliveries to the delivery that generated them.

Existing component rows have no link (it cannot be inferred reliably) and stay independent.

Revision ID: 0030_package_delivery_parent
Revises: 0029_producer_own_packaging
Create Date: 2026-12-03 01:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "0030_package_delivery_parent"
down_revision = "0029_producer_own_packaging"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("package_deliveries", sa.Column("parent_delivery_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_package_deliveries_parent_delivery_id",
        "package_deliveries",
        "package_deliveries",
        ["parent_delivery_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "ix_package_deliveries_parent_delivery_id", "package_deliveries", ["parent_delivery_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_package_deliveries_parent_delivery_id", table_name="package_deliveries")
    op.drop_constraint(
        "fk_package_deliveries_parent_delivery_id", "package_deliveries", type_="foreignkey"
    )
    op.drop_column("package_deliveries", "parent_delivery_id")

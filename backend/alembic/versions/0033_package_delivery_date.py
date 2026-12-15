"""Add delivery date to package deliveries.

Revision ID: 0033_package_delivery_date
Revises: 0032_trade_name
Create Date: 2026-12-14 10:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "0033_package_delivery_date"
down_revision = "0032_trade_name"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "package_deliveries",
        sa.Column("delivery_date", sa.Date(), nullable=True),
    )
    # Envios existentes ficam com o dia em que foram registrados.
    op.execute("UPDATE package_deliveries SET delivery_date = created_at::date")
    op.alter_column(
        "package_deliveries",
        "delivery_date",
        nullable=False,
        server_default=sa.text("CURRENT_DATE"),
    )
    op.create_index(
        "ix_package_deliveries_delivery_date", "package_deliveries", ["delivery_date"]
    )


def downgrade() -> None:
    op.drop_index("ix_package_deliveries_delivery_date", table_name="package_deliveries")
    op.drop_column("package_deliveries", "delivery_date")

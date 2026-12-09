"""Add own packaging flag to producers.

Freights for producers with this flag start with own packaging enabled.

Revision ID: 0029_producer_own_packaging
Revises: 0028_drop_price_unit
Create Date: 2026-12-03 00:30:00
"""

from alembic import op
import sqlalchemy as sa


revision = "0029_producer_own_packaging"
down_revision = "0028_drop_price_unit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "producers",
        sa.Column("uses_own_packaging", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("producers", "uses_own_packaging")

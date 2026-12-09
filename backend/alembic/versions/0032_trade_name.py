"""Add trade name (nome fantasia) to producers and companies.

Revision ID: 0032_trade_name
Revises: 0031_diesel_tanks
Create Date: 2026-12-08 23:30:00
"""

from alembic import op
import sqlalchemy as sa


revision = "0032_trade_name"
down_revision = "0031_diesel_tanks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("producers", sa.Column("trade_name", sa.String(length=255), nullable=True))
    op.add_column("companies", sa.Column("trade_name", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("companies", "trade_name")
    op.drop_column("producers", "trade_name")

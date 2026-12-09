"""Create diesel tank control tables.

Revision ID: 0031_diesel_tanks
Revises: 0030_package_delivery_parent
Create Date: 2026-12-08 22:30:00
"""

from alembic import op
import sqlalchemy as sa


revision = "0031_diesel_tanks"
down_revision = "0030_package_delivery_parent"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "diesel_tanks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("capacity_liters", sa.Numeric(10, 2), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("name", name="uq_diesel_tanks_name"),
        sa.CheckConstraint("capacity_liters > 0", name="ck_diesel_tanks_capacity_positive"),
    )

    op.create_table(
        "diesel_entries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tank_id", sa.Integer(), sa.ForeignKey("diesel_tanks.id"), nullable=False),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("liters", sa.Numeric(10, 2), nullable=False),
        sa.Column("unit_price", sa.Numeric(10, 4), nullable=False),
        sa.Column("supplier", sa.String(length=150), nullable=True),
        sa.Column("invoice_number", sa.String(length=50), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("liters > 0", name="ck_diesel_entries_liters_positive"),
        sa.CheckConstraint("unit_price >= 0", name="ck_diesel_entries_unit_price_non_negative"),
    )
    op.create_index("ix_diesel_entries_tank_id", "diesel_entries", ["tank_id"])
    op.create_index("ix_diesel_entries_entry_date", "diesel_entries", ["entry_date"])

    op.create_table(
        "diesel_fuelings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tank_id", sa.Integer(), sa.ForeignKey("diesel_tanks.id"), nullable=False),
        sa.Column("veiculo_id", sa.Integer(), sa.ForeignKey("veiculos.id"), nullable=False),
        sa.Column("fueling_date", sa.Date(), nullable=False),
        sa.Column("liters", sa.Numeric(10, 2), nullable=False),
        sa.Column("odometer_km", sa.Numeric(10, 2), nullable=True),
        sa.Column("driver_name", sa.String(length=255), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("liters > 0", name="ck_diesel_fuelings_liters_positive"),
    )
    op.create_index("ix_diesel_fuelings_tank_id", "diesel_fuelings", ["tank_id"])
    op.create_index("ix_diesel_fuelings_veiculo_id", "diesel_fuelings", ["veiculo_id"])
    op.create_index("ix_diesel_fuelings_fueling_date", "diesel_fuelings", ["fueling_date"])


def downgrade() -> None:
    op.drop_index("ix_diesel_fuelings_fueling_date", table_name="diesel_fuelings")
    op.drop_index("ix_diesel_fuelings_veiculo_id", table_name="diesel_fuelings")
    op.drop_index("ix_diesel_fuelings_tank_id", table_name="diesel_fuelings")
    op.drop_table("diesel_fuelings")
    op.drop_index("ix_diesel_entries_entry_date", table_name="diesel_entries")
    op.drop_index("ix_diesel_entries_tank_id", table_name="diesel_entries")
    op.drop_table("diesel_entries")
    op.drop_table("diesel_tanks")

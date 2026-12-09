"""SQLAlchemy models for diesel tank control (tanks, entries and fuelings)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class DieselTank(Base):
    __tablename__ = "diesel_tanks"
    __table_args__ = (
        UniqueConstraint("name", name="uq_diesel_tanks_name"),
        CheckConstraint("capacity_liters > 0", name="ck_diesel_tanks_capacity_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    capacity_liters: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    entries: Mapped[list["DieselEntry"]] = relationship(back_populates="tank")
    fuelings: Mapped[list["DieselFueling"]] = relationship(back_populates="tank")


class DieselEntry(Base):
    __tablename__ = "diesel_entries"
    __table_args__ = (
        CheckConstraint("liters > 0", name="ck_diesel_entries_liters_positive"),
        CheckConstraint("unit_price >= 0", name="ck_diesel_entries_unit_price_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tank_id: Mapped[int] = mapped_column(ForeignKey("diesel_tanks.id"), nullable=False, index=True)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    liters: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    supplier: Mapped[str | None] = mapped_column(String(150))
    invoice_number: Mapped[str | None] = mapped_column(String(50))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    tank: Mapped[DieselTank] = relationship(back_populates="entries")


class DieselFueling(Base):
    __tablename__ = "diesel_fuelings"
    __table_args__ = (CheckConstraint("liters > 0", name="ck_diesel_fuelings_liters_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tank_id: Mapped[int] = mapped_column(ForeignKey("diesel_tanks.id"), nullable=False, index=True)
    veiculo_id: Mapped[int] = mapped_column(ForeignKey("veiculos.id"), nullable=False, index=True)
    fueling_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    liters: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    odometer_km: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    driver_name: Mapped[str | None] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    tank: Mapped[DieselTank] = relationship(back_populates="fuelings")

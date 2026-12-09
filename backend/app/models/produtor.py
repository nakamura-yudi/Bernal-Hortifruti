"""SQLAlchemy model definitions for produtor."""

from __future__ import annotations

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Produtor(Base):
    __tablename__ = "producers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    trade_name: Mapped[str | None] = mapped_column(String(255))
    document: Mapped[str | None] = mapped_column(String(30), unique=True)
    state_registration: Mapped[str | None] = mapped_column(String(30))
    city: Mapped[str | None] = mapped_column(String(120))
    contact: Mapped[str | None] = mapped_column(String(120))
    uses_own_packaging: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    freights: Mapped[list["Frete"]] = relationship(back_populates="producer")
    package_deliveries: Mapped[list["PackageDelivery"]] = relationship(
        back_populates="producer", cascade="all, delete-orphan"
    )
    product_prices: Mapped[list["CompanyProductPrice"]] = relationship(
        back_populates="producer", cascade="all, delete-orphan"
    )
    pagamentos: Mapped[list["Pagamento"]] = relationship(back_populates="produtor")

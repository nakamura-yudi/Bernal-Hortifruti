from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class PackageDeliveryCreate(BaseModel):
    producer_id: int
    package_type_id: int
    quantity: float = Field(gt=0)
    # Opcional para manter compatível quem já chama a API sem data: assume o dia atual.
    delivery_date: date | None = None
    skip_component_ids: list[int] = []


class PackageDeliveryRead(BaseModel):
    id: int
    producer_id: int
    package_type_id: int
    quantity: float
    parent_delivery_id: int | None = None
    delivery_date: date
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

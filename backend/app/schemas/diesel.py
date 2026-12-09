from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class DieselTankCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    capacity_liters: float = Field(gt=0)
    is_active: bool = True
    notes: str | None = None


class DieselTankRead(DieselTankCreate):
    id: int
    balance_liters: float
    total_in_liters: float
    total_out_liters: float
    average_price: float | None


class DieselEntryCreate(BaseModel):
    tank_id: int
    entry_date: date
    liters: float = Field(gt=0)
    unit_price: float = Field(ge=0)
    supplier: str | None = Field(default=None, max_length=150)
    invoice_number: str | None = Field(default=None, max_length=50)
    notes: str | None = None


class DieselEntryRead(DieselEntryCreate):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DieselFuelingCreate(BaseModel):
    tank_id: int
    veiculo_id: int
    fueling_date: date
    liters: float = Field(gt=0)
    odometer_km: float | None = Field(default=None, ge=0)
    driver_name: str | None = Field(default=None, max_length=255)
    notes: str | None = None


class DieselFuelingRead(DieselFuelingCreate):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VehicleConsumptionRead(BaseModel):
    veiculo_id: int
    total_liters: float
    fuelings: int
    km_traveled: float | None
    km_per_liter: float | None

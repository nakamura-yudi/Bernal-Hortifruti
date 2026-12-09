from collections.abc import Callable
from datetime import date
from typing import TypeVar

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, require_permissions
from app.models.diesel import DieselEntry, DieselFueling
from app.schemas.diesel import (
    DieselEntryCreate,
    DieselEntryRead,
    DieselFuelingCreate,
    DieselFuelingRead,
    DieselTankCreate,
    DieselTankRead,
    VehicleConsumptionRead,
)
from app.services.diesel_service import DieselNotFoundError, DieselRuleError, DieselService

tanks_router = APIRouter(prefix="/tanques-diesel", tags=["Diesel"])
entries_router = APIRouter(prefix="/entradas-diesel", tags=["Diesel"])
fuelings_router = APIRouter(prefix="/abastecimentos", tags=["Diesel"])

T = TypeVar("T")


def _run(action: Callable[[], T]) -> T:
    try:
        return action()
    except DieselNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DieselRuleError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


def _tank_read(service: DieselService, tank_id: int) -> DieselTankRead:
    summary = next(item for item in service.tank_summaries() if item["id"] == tank_id)
    return DieselTankRead.model_validate(summary)


# ── Tanks ────────────────────────────────────────────────────────────────────


@tanks_router.get("", response_model=list[DieselTankRead])
def list_tanks(
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:view")),
) -> list[DieselTankRead]:
    return [DieselTankRead.model_validate(item) for item in DieselService(db).tank_summaries()]


@tanks_router.post("", response_model=DieselTankRead, status_code=status.HTTP_201_CREATED)
def create_tank(
    payload: DieselTankCreate,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:edit")),
) -> DieselTankRead:
    service = DieselService(db)
    tank = _run(lambda: service.create_tank(payload))
    return _tank_read(service, tank.id)


@tanks_router.put("/{tank_id}", response_model=DieselTankRead)
def update_tank(
    tank_id: int,
    payload: DieselTankCreate,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:edit")),
) -> DieselTankRead:
    service = DieselService(db)
    _run(lambda: service.update_tank(tank_id, payload))
    return _tank_read(service, tank_id)


@tanks_router.delete("/{tank_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tank(
    tank_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:edit")),
) -> None:
    _run(lambda: DieselService(db).delete_tank(tank_id))


# ── Entries ──────────────────────────────────────────────────────────────────


@entries_router.get("", response_model=list[DieselEntryRead])
def list_entries(
    tank_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:view")),
) -> list[DieselEntryRead]:
    query = select(DieselEntry).order_by(DieselEntry.entry_date.desc(), DieselEntry.id.desc())
    if tank_id is not None:
        query = query.where(DieselEntry.tank_id == tank_id)
    return [DieselEntryRead.model_validate(item) for item in db.scalars(query)]


@entries_router.post("", response_model=DieselEntryRead, status_code=status.HTTP_201_CREATED)
def create_entry(
    payload: DieselEntryCreate,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:edit")),
) -> DieselEntryRead:
    return DieselEntryRead.model_validate(_run(lambda: DieselService(db).create_entry(payload)))


@entries_router.put("/{entry_id}", response_model=DieselEntryRead)
def update_entry(
    entry_id: int,
    payload: DieselEntryCreate,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:edit")),
) -> DieselEntryRead:
    return DieselEntryRead.model_validate(_run(lambda: DieselService(db).update_entry(entry_id, payload)))


@entries_router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(
    entry_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:edit")),
) -> None:
    _run(lambda: DieselService(db).delete_entry(entry_id))


# ── Fuelings ─────────────────────────────────────────────────────────────────


@fuelings_router.get("/consumo", response_model=list[VehicleConsumptionRead])
def vehicle_consumption(
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:view")),
) -> list[VehicleConsumptionRead]:
    rows = DieselService(db).vehicle_consumption(start=start, end=end)
    return [VehicleConsumptionRead.model_validate(row) for row in rows]


@fuelings_router.get("", response_model=list[DieselFuelingRead])
def list_fuelings(
    tank_id: int | None = Query(default=None),
    veiculo_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:view")),
) -> list[DieselFuelingRead]:
    query = select(DieselFueling).order_by(DieselFueling.fueling_date.desc(), DieselFueling.id.desc())
    if tank_id is not None:
        query = query.where(DieselFueling.tank_id == tank_id)
    if veiculo_id is not None:
        query = query.where(DieselFueling.veiculo_id == veiculo_id)
    return [DieselFuelingRead.model_validate(item) for item in db.scalars(query)]


@fuelings_router.post("", response_model=DieselFuelingRead, status_code=status.HTTP_201_CREATED)
def create_fueling(
    payload: DieselFuelingCreate,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:edit")),
) -> DieselFuelingRead:
    return DieselFuelingRead.model_validate(_run(lambda: DieselService(db).create_fueling(payload)))


@fuelings_router.put("/{fueling_id}", response_model=DieselFuelingRead)
def update_fueling(
    fueling_id: int,
    payload: DieselFuelingCreate,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:edit")),
) -> DieselFuelingRead:
    return DieselFuelingRead.model_validate(_run(lambda: DieselService(db).update_fueling(fueling_id, payload)))


@fuelings_router.delete("/{fueling_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_fueling(
    fueling_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("diesel:edit")),
) -> None:
    _run(lambda: DieselService(db).delete_fueling(fueling_id))

"""Service layer for diesel tank control: stock balance, entries, fuelings and consumption."""

from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.diesel import DieselEntry, DieselFueling, DieselTank
from app.models.veiculo import Veiculo
from app.schemas.diesel import DieselEntryCreate, DieselFuelingCreate, DieselTankCreate

ZERO = Decimal("0")


class DieselNotFoundError(LookupError):
    pass


class DieselRuleError(ValueError):
    pass


def _dec(value: float | Decimal | None) -> Decimal | None:
    return None if value is None else Decimal(str(value))


class DieselService:
    def __init__(self, session: Session) -> None:
        self.session = session

    # ── Tanks ────────────────────────────────────────────────────────────────

    def create_tank(self, payload: DieselTankCreate) -> DieselTank:
        self._ensure_unique_name(payload.name)
        tank = DieselTank()
        self._apply_tank(tank, payload)
        self.session.add(tank)
        self.session.commit()
        self.session.refresh(tank)
        return tank

    def update_tank(self, tank_id: int, payload: DieselTankCreate) -> DieselTank:
        tank = self._get_tank(tank_id)
        self._ensure_unique_name(payload.name, exclude_tank_id=tank_id)
        balance = self.tank_balance(tank_id)
        if _dec(payload.capacity_liters) < balance:
            raise DieselRuleError(
                f"A capacidade não pode ser menor que o saldo atual do tanque ({balance} L)"
            )
        self._apply_tank(tank, payload)
        self.session.commit()
        self.session.refresh(tank)
        return tank

    def delete_tank(self, tank_id: int) -> None:
        tank = self._get_tank(tank_id)
        has_entries = self.session.scalar(select(DieselEntry.id).where(DieselEntry.tank_id == tank_id).limit(1))
        has_fuelings = self.session.scalar(
            select(DieselFueling.id).where(DieselFueling.tank_id == tank_id).limit(1)
        )
        if has_entries or has_fuelings:
            raise DieselRuleError("Tanque com movimentações não pode ser excluído; desative-o")
        self.session.delete(tank)
        self.session.commit()

    def tank_balance(
        self,
        tank_id: int,
        exclude_entry_id: int | None = None,
        exclude_fueling_id: int | None = None,
    ) -> Decimal:
        self._get_tank(tank_id)
        entries = select(func.coalesce(func.sum(DieselEntry.liters), 0)).where(DieselEntry.tank_id == tank_id)
        if exclude_entry_id is not None:
            entries = entries.where(DieselEntry.id != exclude_entry_id)
        fuelings = select(func.coalesce(func.sum(DieselFueling.liters), 0)).where(
            DieselFueling.tank_id == tank_id
        )
        if exclude_fueling_id is not None:
            fuelings = fuelings.where(DieselFueling.id != exclude_fueling_id)
        return _dec(self.session.scalar(entries)) - _dec(self.session.scalar(fuelings))

    def tank_summaries(self) -> list[dict]:
        entries = {
            row.tank_id: row
            for row in self.session.execute(
                select(
                    DieselEntry.tank_id,
                    func.sum(DieselEntry.liters).label("liters"),
                    func.sum(DieselEntry.liters * DieselEntry.unit_price).label("cost"),
                ).group_by(DieselEntry.tank_id)
            )
        }
        fuelings = dict(
            self.session.execute(
                select(DieselFueling.tank_id, func.sum(DieselFueling.liters)).group_by(DieselFueling.tank_id)
            ).all()
        )
        summaries = []
        for tank in self.session.scalars(select(DieselTank).order_by(DieselTank.name)):
            entry = entries.get(tank.id)
            total_in = _dec(entry.liters) if entry else ZERO
            total_out = _dec(fuelings.get(tank.id)) or ZERO
            average_price = (
                (_dec(entry.cost) / total_in).quantize(Decimal("0.0001")) if entry and total_in > 0 else None
            )
            summaries.append(
                {
                    "id": tank.id,
                    "name": tank.name,
                    "capacity_liters": _dec(tank.capacity_liters),
                    "is_active": tank.is_active,
                    "notes": tank.notes,
                    "total_in_liters": total_in,
                    "total_out_liters": total_out,
                    "balance_liters": total_in - total_out,
                    "average_price": average_price,
                }
            )
        return summaries

    # ── Entries ──────────────────────────────────────────────────────────────

    def create_entry(self, payload: DieselEntryCreate) -> DieselEntry:
        self._ensure_entry_fits(payload)
        entry = DieselEntry()
        self._apply_entry(entry, payload)
        self.session.add(entry)
        self.session.commit()
        self.session.refresh(entry)
        return entry

    def update_entry(self, entry_id: int, payload: DieselEntryCreate) -> DieselEntry:
        entry = self._get(DieselEntry, entry_id, "Entrada de diesel")
        if entry.tank_id != payload.tank_id:
            self._ensure_not_negative(entry.tank_id, exclude_entry_id=entry.id)
        self._ensure_entry_fits(payload, exclude_entry_id=entry.id)
        if entry.tank_id == payload.tank_id:
            remaining = self.tank_balance(entry.tank_id, exclude_entry_id=entry.id) + _dec(payload.liters)
            if remaining < 0:
                raise DieselRuleError("O diesel desta entrada já foi consumido; o saldo ficaria negativo")
        self._apply_entry(entry, payload)
        self.session.commit()
        self.session.refresh(entry)
        return entry

    def delete_entry(self, entry_id: int) -> None:
        entry = self._get(DieselEntry, entry_id, "Entrada de diesel")
        self._ensure_not_negative(entry.tank_id, exclude_entry_id=entry.id)
        self.session.delete(entry)
        self.session.commit()

    # ── Fuelings ─────────────────────────────────────────────────────────────

    def create_fueling(self, payload: DieselFuelingCreate) -> DieselFueling:
        self._ensure_fueling_fits(payload)
        fueling = DieselFueling()
        self._apply_fueling(fueling, payload)
        self.session.add(fueling)
        self.session.commit()
        self.session.refresh(fueling)
        return fueling

    def update_fueling(self, fueling_id: int, payload: DieselFuelingCreate) -> DieselFueling:
        fueling = self._get(DieselFueling, fueling_id, "Abastecimento")
        self._ensure_fueling_fits(payload, exclude_fueling_id=fueling.id)
        self._apply_fueling(fueling, payload)
        self.session.commit()
        self.session.refresh(fueling)
        return fueling

    def delete_fueling(self, fueling_id: int) -> None:
        self.session.delete(self._get(DieselFueling, fueling_id, "Abastecimento"))
        self.session.commit()

    # ── Consumption ──────────────────────────────────────────────────────────

    def vehicle_consumption(self, start: date | None = None, end: date | None = None) -> list[dict]:
        query = select(DieselFueling).order_by(
            DieselFueling.veiculo_id, DieselFueling.fueling_date, DieselFueling.id
        )
        if start is not None:
            query = query.where(DieselFueling.fueling_date >= start)
        if end is not None:
            query = query.where(DieselFueling.fueling_date <= end)

        by_vehicle: dict[int, list[DieselFueling]] = defaultdict(list)
        for fueling in self.session.scalars(query):
            by_vehicle[fueling.veiculo_id].append(fueling)

        result = []
        for veiculo_id, fuelings in by_vehicle.items():
            km_traveled, km_per_liter = self._full_tank_consumption(fuelings)
            result.append(
                {
                    "veiculo_id": veiculo_id,
                    "total_liters": sum((_dec(f.liters) for f in fuelings), ZERO),
                    "fuelings": len(fuelings),
                    "km_traveled": km_traveled,
                    "km_per_liter": km_per_liter,
                }
            )
        return result

    @staticmethod
    def _full_tank_consumption(fuelings: list[DieselFueling]) -> tuple[Decimal | None, Decimal | None]:
        # Full-tank method: the distance between the first and last odometer readings
        # was driven with the diesel put in after the first reading.
        readings = sorted(
            (f for f in fuelings if f.odometer_km is not None),
            key=lambda f: (f.fueling_date, _dec(f.odometer_km), f.id),
        )
        if len(readings) < 2:
            return None, None
        km_traveled = _dec(readings[-1].odometer_km) - _dec(readings[0].odometer_km)
        liters = sum((_dec(f.liters) for f in readings[1:]), ZERO)
        if km_traveled <= 0 or liters <= 0:
            return km_traveled, None
        return km_traveled, (km_traveled / liters).quantize(Decimal("0.01"))

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _get(self, model, item_id: int, label: str):
        item = self.session.get(model, item_id)
        if not item:
            raise DieselNotFoundError(f"{label} não encontrado(a): {item_id}")
        return item

    def _get_tank(self, tank_id: int) -> DieselTank:
        return self._get(DieselTank, tank_id, "Tanque")

    def _get_active_tank(self, tank_id: int) -> DieselTank:
        tank = self._get_tank(tank_id)
        if not tank.is_active:
            raise DieselRuleError(f"O tanque {tank.name} está inativo")
        return tank

    def _ensure_entry_fits(self, payload: DieselEntryCreate, exclude_entry_id: int | None = None) -> None:
        tank = self._get_active_tank(payload.tank_id)
        new_balance = self.tank_balance(tank.id, exclude_entry_id=exclude_entry_id) + _dec(payload.liters)
        if new_balance > _dec(tank.capacity_liters):
            free = _dec(tank.capacity_liters) - (new_balance - _dec(payload.liters))
            raise DieselRuleError(f"A entrada excede a capacidade do tanque {tank.name}; espaço livre: {free} L")

    def _ensure_fueling_fits(
        self, payload: DieselFuelingCreate, exclude_fueling_id: int | None = None
    ) -> None:
        tank = self._get_active_tank(payload.tank_id)
        self._get(Veiculo, payload.veiculo_id, "Veículo")
        available = self.tank_balance(tank.id, exclude_fueling_id=exclude_fueling_id)
        if _dec(payload.liters) > available:
            raise DieselRuleError(f"Saldo insuficiente no tanque {tank.name}; disponível: {available} L")

    def _ensure_not_negative(self, tank_id: int, exclude_entry_id: int) -> None:
        if self.tank_balance(tank_id, exclude_entry_id=exclude_entry_id) < 0:
            raise DieselRuleError("O diesel desta entrada já foi consumido; o saldo ficaria negativo")

    def _ensure_unique_name(self, name: str, exclude_tank_id: int | None = None) -> None:
        query = select(DieselTank.id).where(func.lower(DieselTank.name) == name.strip().lower())
        if exclude_tank_id is not None:
            query = query.where(DieselTank.id != exclude_tank_id)
        if self.session.scalar(query.limit(1)):
            raise DieselRuleError("Já existe um tanque com esse nome")

    @staticmethod
    def _apply_tank(tank: DieselTank, payload: DieselTankCreate) -> None:
        tank.name = payload.name.strip()
        tank.capacity_liters = _dec(payload.capacity_liters)
        tank.is_active = payload.is_active
        tank.notes = payload.notes

    @staticmethod
    def _apply_entry(entry: DieselEntry, payload: DieselEntryCreate) -> None:
        entry.tank_id = payload.tank_id
        entry.entry_date = payload.entry_date
        entry.liters = _dec(payload.liters)
        entry.unit_price = _dec(payload.unit_price)
        entry.supplier = payload.supplier
        entry.invoice_number = payload.invoice_number
        entry.notes = payload.notes

    @staticmethod
    def _apply_fueling(fueling: DieselFueling, payload: DieselFuelingCreate) -> None:
        fueling.tank_id = payload.tank_id
        fueling.veiculo_id = payload.veiculo_id
        fueling.fueling_date = payload.fueling_date
        fueling.liters = _dec(payload.liters)
        fueling.odometer_km = _dec(payload.odometer_km)
        fueling.driver_name = payload.driver_name
        fueling.notes = payload.notes

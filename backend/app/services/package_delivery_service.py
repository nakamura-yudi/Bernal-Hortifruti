"""Service layer for package deliveries to producers."""

from datetime import date

from sqlalchemy.orm import Session

from app.models.embalagem import Embalagem
from app.models.package_delivery import PackageDelivery
from app.models.produtor import Produtor
from app.schemas.package_delivery import PackageDeliveryCreate
from app.services.embalagem_service import expand_components


class PackageDeliveryNotFoundError(LookupError):
    pass


class PackageDeliveryService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, payload: PackageDeliveryCreate) -> PackageDelivery:
        self._ensure_entities(payload)
        delivery = PackageDelivery(
            producer_id=payload.producer_id,
            package_type_id=payload.package_type_id,
            quantity=payload.quantity,
            delivery_date=self._delivery_date(payload),
        )
        delivery.component_deliveries = self._build_components(payload)
        self.session.add(delivery)
        self.session.commit()
        self.session.refresh(delivery)
        return delivery

    def update(self, delivery_id: int, payload: PackageDeliveryCreate) -> PackageDelivery:
        delivery = self._get(delivery_id)
        if delivery.parent_delivery_id is not None:
            raise ValueError("Linked package deliveries are edited through their parent delivery")
        self._ensure_entities(payload)
        delivery.producer_id = payload.producer_id
        delivery.package_type_id = payload.package_type_id
        delivery.quantity = payload.quantity
        delivery.delivery_date = self._delivery_date(payload)
        delivery.component_deliveries.clear()
        self.session.flush()
        delivery.component_deliveries = self._build_components(payload)
        self.session.commit()
        self.session.refresh(delivery)
        return delivery

    def delete(self, delivery_id: int) -> None:
        self.session.delete(self._get(delivery_id))
        self.session.commit()

    def _get(self, delivery_id: int) -> PackageDelivery:
        delivery = self.session.get(PackageDelivery, delivery_id)
        if not delivery:
            raise PackageDeliveryNotFoundError(f"Package delivery not found: {delivery_id}")
        return delivery

    def _ensure_entities(self, payload: PackageDeliveryCreate) -> None:
        if not self.session.get(Produtor, payload.producer_id):
            raise ValueError(f"Producer not found: {payload.producer_id}")
        if not self.session.get(Embalagem, payload.package_type_id):
            raise ValueError(f"Package type not found: {payload.package_type_id}")

    @staticmethod
    def _delivery_date(payload: PackageDeliveryCreate) -> date:
        return payload.delivery_date or date.today()

    def _build_components(self, payload: PackageDeliveryCreate) -> list[PackageDelivery]:
        skipped = set(payload.skip_component_ids)
        return [
            PackageDelivery(
                producer_id=payload.producer_id,
                package_type_id=comp["package_type_id"],
                quantity=comp["quantity"],
                delivery_date=self._delivery_date(payload),
            )
            for comp in expand_components(self.session, payload.package_type_id, payload.quantity)
            if comp["package_type_id"] not in skipped
        ]

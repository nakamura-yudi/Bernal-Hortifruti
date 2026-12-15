from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, require_permissions
from app.models.package_delivery import PackageDelivery
from app.schemas.package_delivery import PackageDeliveryCreate, PackageDeliveryRead
from app.services.package_delivery_service import (
    PackageDeliveryNotFoundError,
    PackageDeliveryService,
)

router = APIRouter(prefix="/package-deliveries", tags=["PackageDeliveries"])


@router.get("", response_model=list[PackageDeliveryRead])
def list_package_deliveries(
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("package:move")),
) -> list[PackageDeliveryRead]:
    deliveries = db.scalars(select(PackageDelivery).order_by(
            PackageDelivery.delivery_date.desc(), PackageDelivery.created_at.desc()
        )).all()
    return [PackageDeliveryRead.model_validate(item) for item in deliveries]


@router.post("", response_model=PackageDeliveryRead, status_code=status.HTTP_201_CREATED)
def create_package_delivery(
    payload: PackageDeliveryCreate,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("package:move")),
) -> PackageDeliveryRead:
    try:
        delivery = PackageDeliveryService(db).create(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return PackageDeliveryRead.model_validate(delivery)


@router.put("/{delivery_id}", response_model=PackageDeliveryRead)
def update_package_delivery(
    delivery_id: int,
    payload: PackageDeliveryCreate,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("package:move")),
) -> PackageDeliveryRead:
    try:
        delivery = PackageDeliveryService(db).update(delivery_id, payload)
    except PackageDeliveryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return PackageDeliveryRead.model_validate(delivery)


@router.delete("/{delivery_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_package_delivery(
    delivery_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("package:move")),
) -> None:
    try:
        PackageDeliveryService(db).delete(delivery_id)
    except PackageDeliveryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.embalagem import Embalagem, PackageTypeComponent
from app.models.package_delivery import PackageDelivery
from app.models.produtor import Produtor
from app.schemas.package_delivery import PackageDeliveryCreate
from app.services.package_delivery_service import (
    PackageDeliveryNotFoundError,
    PackageDeliveryService,
)


@pytest.fixture()
def caixa_com_tampa_e_divisoria(db_session):
    produtor = Produtor(name="Produtor X")
    outro_produtor = Produtor(name="Produtor Y")
    caixa = Embalagem(name="Caixa", unit_price=2)
    tampa = Embalagem(name="Tampa", unit_price=1)
    divisoria = Embalagem(name="Divisoria", unit_price=1)
    db_session.add_all([produtor, outro_produtor, caixa, tampa, divisoria])
    db_session.flush()
    db_session.add_all(
        [
            PackageTypeComponent(parent_id=caixa.id, component_id=tampa.id, quantity=1),
            PackageTypeComponent(parent_id=caixa.id, component_id=divisoria.id, quantity=2),
        ]
    )
    db_session.commit()
    return produtor, outro_produtor, caixa, tampa, divisoria


def _sent(db_session) -> dict[int, Decimal]:
    rows = db_session.scalars(select(PackageDelivery)).all()
    return {row.package_type_id: Decimal(str(row.quantity)) for row in rows}


def test_envio_inclui_embalagens_vinculadas_por_padrao(db_session, caixa_com_tampa_e_divisoria):
    produtor, _, caixa, tampa, divisoria = caixa_com_tampa_e_divisoria

    PackageDeliveryService(db_session).create(
        PackageDeliveryCreate(producer_id=produtor.id, package_type_id=caixa.id, quantity=10)
    )

    assert _sent(db_session) == {caixa.id: Decimal("10"), tampa.id: Decimal("10"), divisoria.id: Decimal("20")}


def test_envio_pode_deixar_de_mandar_embalagens_vinculadas(db_session, caixa_com_tampa_e_divisoria):
    produtor, _, caixa, tampa, divisoria = caixa_com_tampa_e_divisoria

    PackageDeliveryService(db_session).create(
        PackageDeliveryCreate(
            producer_id=produtor.id, package_type_id=caixa.id, quantity=10, skip_component_ids=[divisoria.id]
        )
    )

    assert _sent(db_session) == {caixa.id: Decimal("10"), tampa.id: Decimal("10")}


def test_editar_envio_recalcula_embalagens_vinculadas(db_session, caixa_com_tampa_e_divisoria):
    produtor, outro_produtor, caixa, tampa, divisoria = caixa_com_tampa_e_divisoria
    service = PackageDeliveryService(db_session)
    delivery = service.create(
        PackageDeliveryCreate(producer_id=produtor.id, package_type_id=caixa.id, quantity=10)
    )

    service.update(
        delivery.id,
        PackageDeliveryCreate(
            producer_id=outro_produtor.id, package_type_id=caixa.id, quantity=4, skip_component_ids=[tampa.id]
        ),
    )

    rows = db_session.scalars(select(PackageDelivery)).all()
    assert {row.producer_id for row in rows} == {outro_produtor.id}
    assert _sent(db_session) == {caixa.id: Decimal("4"), divisoria.id: Decimal("8")}


def test_excluir_envio_remove_embalagens_vinculadas(db_session, caixa_com_tampa_e_divisoria):
    produtor, _, caixa, _, _ = caixa_com_tampa_e_divisoria
    service = PackageDeliveryService(db_session)
    delivery = service.create(
        PackageDeliveryCreate(producer_id=produtor.id, package_type_id=caixa.id, quantity=10)
    )

    service.delete(delivery.id)

    assert _sent(db_session) == {}


def test_embalagem_vinculada_pode_ser_excluida_sozinha(db_session, caixa_com_tampa_e_divisoria):
    produtor, _, caixa, tampa, divisoria = caixa_com_tampa_e_divisoria
    service = PackageDeliveryService(db_session)
    service.create(PackageDeliveryCreate(producer_id=produtor.id, package_type_id=caixa.id, quantity=10))
    tampa_row = db_session.scalar(select(PackageDelivery).where(PackageDelivery.package_type_id == tampa.id))

    service.delete(tampa_row.id)

    assert _sent(db_session) == {caixa.id: Decimal("10"), divisoria.id: Decimal("20")}


def test_embalagem_vinculada_nao_e_editada_diretamente(db_session, caixa_com_tampa_e_divisoria):
    produtor, _, caixa, tampa, _ = caixa_com_tampa_e_divisoria
    service = PackageDeliveryService(db_session)
    service.create(PackageDeliveryCreate(producer_id=produtor.id, package_type_id=caixa.id, quantity=10))
    tampa_row = db_session.scalar(select(PackageDelivery).where(PackageDelivery.package_type_id == tampa.id))

    with pytest.raises(ValueError):
        service.update(
            tampa_row.id,
            PackageDeliveryCreate(producer_id=produtor.id, package_type_id=tampa.id, quantity=1),
        )


@pytest.mark.parametrize("action", ["update", "delete"])
def test_envio_inexistente(db_session, caixa_com_tampa_e_divisoria, action):
    produtor, _, caixa, _, _ = caixa_com_tampa_e_divisoria
    service = PackageDeliveryService(db_session)

    with pytest.raises(PackageDeliveryNotFoundError):
        if action == "update":
            service.update(
                999, PackageDeliveryCreate(producer_id=produtor.id, package_type_id=caixa.id, quantity=1)
            )
        else:
            service.delete(999)


def test_envio_com_produtor_ou_embalagem_inexistente_e_recusado(db_session, caixa_com_tampa_e_divisoria):
    produtor, _, caixa, _, _ = caixa_com_tampa_e_divisoria
    service = PackageDeliveryService(db_session)

    with pytest.raises(ValueError):
        service.create(PackageDeliveryCreate(producer_id=999, package_type_id=caixa.id, quantity=1))
    with pytest.raises(ValueError):
        service.create(PackageDeliveryCreate(producer_id=produtor.id, package_type_id=999, quantity=1))


def _datas(db_session) -> set:
    return {row.delivery_date for row in db_session.scalars(select(PackageDelivery)).all()}


def test_envio_registra_a_data_informada_inclusive_nas_vinculadas(db_session, caixa_com_tampa_e_divisoria):
    from datetime import date

    produtor, _, caixa, _, _ = caixa_com_tampa_e_divisoria

    PackageDeliveryService(db_session).create(
        PackageDeliveryCreate(
            producer_id=produtor.id, package_type_id=caixa.id, quantity=10, delivery_date=date(2026, 12, 3)
        )
    )

    assert _datas(db_session) == {date(2026, 12, 3)}


def test_envio_sem_data_assume_hoje(db_session, caixa_com_tampa_e_divisoria):
    from datetime import date

    produtor, _, caixa, _, _ = caixa_com_tampa_e_divisoria

    PackageDeliveryService(db_session).create(
        PackageDeliveryCreate(producer_id=produtor.id, package_type_id=caixa.id, quantity=1)
    )

    assert _datas(db_session) == {date.today()}


def test_editar_envio_altera_a_data_inclusive_das_vinculadas(db_session, caixa_com_tampa_e_divisoria):
    from datetime import date

    produtor, _, caixa, _, _ = caixa_com_tampa_e_divisoria
    service = PackageDeliveryService(db_session)
    envio = service.create(
        PackageDeliveryCreate(
            producer_id=produtor.id, package_type_id=caixa.id, quantity=10, delivery_date=date(2026, 12, 3)
        )
    )

    service.update(
        envio.id,
        PackageDeliveryCreate(
            producer_id=produtor.id, package_type_id=caixa.id, quantity=10, delivery_date=date(2026, 12, 5)
        ),
    )

    assert _datas(db_session) == {date(2026, 12, 5)}

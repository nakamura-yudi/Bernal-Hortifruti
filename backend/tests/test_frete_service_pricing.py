from decimal import Decimal

import pytest

from app.models.company_product_price import CompanyProductPrice
from app.models.frete import FreightServiceRate
from app.models.produto import Produto
from app.models.produtor import Produtor
from app.services.frete_service import FreteService


@pytest.fixture()
def tomate_com_tarifa_padrao(db_session):
    produtor = Produtor(name="Produtor X")
    outro_produtor = Produtor(name="Produtor Y")
    produto = Produto(name="Tomate")
    db_session.add_all([produtor, outro_produtor, produto])
    db_session.flush()
    db_session.add(FreightServiceRate(product_id=produto.id, rate_per_unit=3))
    db_session.flush()
    return produtor, outro_produtor, produto


def test_usa_preco_da_lista_do_produtor(db_session, tomate_com_tarifa_padrao):
    produtor, _, produto = tomate_com_tarifa_padrao
    db_session.add(CompanyProductPrice(producer_id=produtor.id, product_id=produto.id, unit_price=5))
    db_session.flush()

    rate = FreteService(db_session)._resolve_unit_rate(produtor.id, produto.id)

    assert rate == Decimal("5.00")


def test_preco_de_um_produtor_nao_vale_para_outro(db_session, tomate_com_tarifa_padrao):
    produtor, outro_produtor, produto = tomate_com_tarifa_padrao
    db_session.add(CompanyProductPrice(producer_id=produtor.id, product_id=produto.id, unit_price=5))
    db_session.flush()

    rate = FreteService(db_session)._resolve_unit_rate(outro_produtor.id, produto.id)

    assert rate == Decimal("3.00")


def test_sem_preco_na_lista_usa_tarifa_padrao_do_produto(db_session, tomate_com_tarifa_padrao):
    produtor, _, produto = tomate_com_tarifa_padrao

    rate = FreteService(db_session)._resolve_unit_rate(produtor.id, produto.id)

    assert rate == Decimal("3.00")

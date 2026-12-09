from datetime import date
from decimal import Decimal

import pytest

from app.models.veiculo import Veiculo
from app.schemas.diesel import DieselEntryCreate, DieselFuelingCreate, DieselTankCreate
from app.services.diesel_service import DieselNotFoundError, DieselRuleError, DieselService


@pytest.fixture()
def service(db_session):
    return DieselService(db_session)


@pytest.fixture()
def caminhao(db_session):
    veiculo = Veiculo(
        plate="ABC1D23", model="Atego", brand="Mercedes", year=2020, type="caminhao", current_km=0, status="ativo"
    )
    db_session.add(veiculo)
    db_session.commit()
    return veiculo


@pytest.fixture()
def tanque(service):
    return service.create_tank(DieselTankCreate(name="Tanque 1", capacity_liters=1000))


def _entrada(tank_id, liters, unit_price=6, day=1):
    return DieselEntryCreate(tank_id=tank_id, entry_date=date(2026, 12, day), liters=liters, unit_price=unit_price)


def _abastecimento(tank_id, veiculo_id, liters, odometer_km=None, day=2):
    return DieselFuelingCreate(
        tank_id=tank_id,
        veiculo_id=veiculo_id,
        fueling_date=date(2026, 12, day),
        liters=liters,
        odometer_km=odometer_km,
    )


def test_saldo_e_entradas_menos_abastecimentos(service, tanque, caminhao):
    service.create_entry(_entrada(tanque.id, 500))
    service.create_entry(_entrada(tanque.id, 300))
    service.create_fueling(_abastecimento(tanque.id, caminhao.id, 120))

    assert service.tank_balance(tanque.id) == Decimal("680")


def test_entrada_acima_da_capacidade_e_recusada(service, tanque):
    service.create_entry(_entrada(tanque.id, 900))

    with pytest.raises(DieselRuleError):
        service.create_entry(_entrada(tanque.id, 101))


def test_abastecimento_acima_do_saldo_e_recusado(service, tanque, caminhao):
    service.create_entry(_entrada(tanque.id, 100))

    with pytest.raises(DieselRuleError):
        service.create_fueling(_abastecimento(tanque.id, caminhao.id, 100.01))


def test_editar_abastecimento_desconta_o_proprio_volume(service, tanque, caminhao):
    service.create_entry(_entrada(tanque.id, 100))
    fueling = service.create_fueling(_abastecimento(tanque.id, caminhao.id, 80))

    service.update_fueling(fueling.id, _abastecimento(tanque.id, caminhao.id, 100))
    assert service.tank_balance(tanque.id) == Decimal("0")

    with pytest.raises(DieselRuleError):
        service.update_fueling(fueling.id, _abastecimento(tanque.id, caminhao.id, 100.5))


def test_editar_entrada_nao_pode_deixar_saldo_negativo(service, tanque, caminhao):
    entry = service.create_entry(_entrada(tanque.id, 100))
    service.create_fueling(_abastecimento(tanque.id, caminhao.id, 70))

    with pytest.raises(DieselRuleError):
        service.update_entry(entry.id, _entrada(tanque.id, 60))


def test_excluir_entrada_ja_consumida_e_recusado(service, tanque, caminhao):
    entry = service.create_entry(_entrada(tanque.id, 100))
    service.create_fueling(_abastecimento(tanque.id, caminhao.id, 10))

    with pytest.raises(DieselRuleError):
        service.delete_entry(entry.id)


def test_excluir_abastecimento_devolve_saldo(service, tanque, caminhao):
    service.create_entry(_entrada(tanque.id, 100))
    fueling = service.create_fueling(_abastecimento(tanque.id, caminhao.id, 40))

    service.delete_fueling(fueling.id)

    assert service.tank_balance(tanque.id) == Decimal("100")


def test_capacidade_nao_pode_ficar_abaixo_do_saldo(service, tanque):
    service.create_entry(_entrada(tanque.id, 600))

    with pytest.raises(DieselRuleError):
        service.update_tank(tanque.id, DieselTankCreate(name="Tanque 1", capacity_liters=500))


def test_tanque_com_movimentacao_nao_pode_ser_excluido(service, tanque):
    service.create_entry(_entrada(tanque.id, 10))

    with pytest.raises(DieselRuleError):
        service.delete_tank(tanque.id)


def test_tanque_sem_movimentacao_pode_ser_excluido(service, tanque):
    service.delete_tank(tanque.id)

    with pytest.raises(DieselNotFoundError):
        service.tank_balance(tanque.id)


def test_tanque_inativo_nao_recebe_movimentacao(service, tanque, caminhao):
    service.create_entry(_entrada(tanque.id, 100))
    service.update_tank(tanque.id, DieselTankCreate(name="Tanque 1", capacity_liters=1000, is_active=False))

    with pytest.raises(DieselRuleError):
        service.create_entry(_entrada(tanque.id, 10))
    with pytest.raises(DieselRuleError):
        service.create_fueling(_abastecimento(tanque.id, caminhao.id, 10))


def test_abastecimento_com_veiculo_ou_tanque_inexistente(service, tanque):
    service.create_entry(_entrada(tanque.id, 100))

    with pytest.raises(DieselNotFoundError):
        service.create_fueling(_abastecimento(tanque.id, 999, 10))
    with pytest.raises(DieselNotFoundError):
        service.create_fueling(_abastecimento(999, 999, 10))


def test_resumo_do_tanque_traz_preco_medio_ponderado(service, tanque, caminhao):
    service.create_entry(_entrada(tanque.id, 100, unit_price=6))
    service.create_entry(_entrada(tanque.id, 300, unit_price=5))
    service.create_fueling(_abastecimento(tanque.id, caminhao.id, 50))

    [summary] = service.tank_summaries()

    assert summary["total_in_liters"] == Decimal("400")
    assert summary["total_out_liters"] == Decimal("50")
    assert summary["balance_liters"] == Decimal("350")
    assert summary["average_price"] == Decimal("5.2500")


def test_resumo_de_tanque_sem_entradas(service, tanque):
    [summary] = service.tank_summaries()

    assert summary["balance_liters"] == Decimal("0")
    assert summary["average_price"] is None


def test_consumo_por_veiculo_calcula_km_por_litro(service, tanque, caminhao):
    service.create_entry(_entrada(tanque.id, 1000))
    service.create_fueling(_abastecimento(tanque.id, caminhao.id, 50, odometer_km=1000, day=2))
    service.create_fueling(_abastecimento(tanque.id, caminhao.id, 80, odometer_km=1400, day=3))
    service.create_fueling(_abastecimento(tanque.id, caminhao.id, 100, odometer_km=1800, day=4))

    [consumo] = service.vehicle_consumption()

    assert consumo["veiculo_id"] == caminhao.id
    assert consumo["total_liters"] == Decimal("230")
    assert consumo["fuelings"] == 3
    assert consumo["km_traveled"] == Decimal("800")
    # Tanque cheio: os litros do primeiro abastecimento não rodaram dentro do período medido.
    assert consumo["km_per_liter"] == Decimal("4.44")


def test_consumo_sem_hodometro_nao_calcula_km_por_litro(service, tanque, caminhao):
    service.create_entry(_entrada(tanque.id, 1000))
    service.create_fueling(_abastecimento(tanque.id, caminhao.id, 50))

    [consumo] = service.vehicle_consumption()

    assert consumo["km_traveled"] is None
    assert consumo["km_per_liter"] is None


def test_consumo_respeita_periodo(service, tanque, caminhao):
    service.create_entry(_entrada(tanque.id, 1000))
    service.create_fueling(_abastecimento(tanque.id, caminhao.id, 50, day=2))
    service.create_fueling(_abastecimento(tanque.id, caminhao.id, 70, day=20))

    [consumo] = service.vehicle_consumption(start=date(2026, 12, 10), end=date(2026, 12, 31))

    assert consumo["total_liters"] == Decimal("70")


def test_nome_de_tanque_duplicado_e_recusado(service, tanque):
    with pytest.raises(DieselRuleError):
        service.create_tank(DieselTankCreate(name="tanque 1 ", capacity_liters=500))

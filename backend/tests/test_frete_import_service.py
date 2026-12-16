from datetime import date

import pytest
from sqlalchemy import select

from app.models.carga import Carga
from app.models.conta_firma import ContaFirma
from app.models.embalagem import Embalagem
from app.models.firma import Firma
from app.models.frete import Frete, FreightServiceRate
from app.models.produto import Produto
from app.models.produtor import Produtor
from app.models.veiculo import Veiculo
from app.schemas.frete_import import FreteComNota, ImportacaoPdfConfirmar, LinhaImportacaoConfirmar
from app.services.frete_import_service import (
    CargaJaPossuiFretes,
    FreteImportService,
    ImportacaoInvalida,
)
from tests.pdf_builder import build_pdf, descarga_page


def _veiculo(db_session, plate="ETU6H22"):
    veiculo = Veiculo(plate=plate, model="Atego", brand="MB", year=2021, type="caminhao")
    db_session.add(veiculo)
    db_session.flush()
    return veiculo


@pytest.fixture()
def cadastros(db_session):
    acerola = Produto(name="Acerola")
    jaca = Produto(name="Jaca")
    caixeta = Embalagem(name="Caixeta", unit_price=2)
    caixa = Embalagem(name="Caixa", unit_price=5)
    leticia = Produtor(name="LETICIA BATISTA")
    jose = Produtor(name="José Sanches", uses_own_packaging=True)
    ap = Firma(name="A.P. Com. Agricola Ltda mod.251/252")
    agata = Firma(name="Comercial Agata Ltda", trade_name="AGATA")
    db_session.add_all([acerola, jaca, caixeta, caixa, leticia, jose, ap, agata])
    db_session.flush()
    db_session.add_all(
        [
            FreightServiceRate(product_id=acerola.id, rate_per_unit=3),
            FreightServiceRate(product_id=jaca.id, rate_per_unit=4),
        ]
    )
    carga = Carga(load_date=date(2026, 12, 1), veiculo_id=_veiculo(db_session).id)
    db_session.add(carga)
    db_session.commit()
    return {
        "acerola": acerola,
        "jaca": jaca,
        "caixeta": caixeta,
        "caixa": caixa,
        "leticia": leticia,
        "jose": jose,
        "ap": ap,
        "agata": agata,
        "carga": carga,
    }


def _pdf(**kwargs):
    return build_pdf(
        [
            descarga_page(
                [
                    (
                        "A.P. Com. Agricola Ltda mod.251/252",
                        [
                            ("Leticia Batista", "Jaca", "Caixas", "10"),
                            ("Leticia Batista", "Acerola", "Caixetas", "18"),
                        ],
                    ),
                    ("AGATA", [("Jose Sanches", "Acerola", "Caixetas", "11")]),
                    ("Firma Desconhecida", [("Produtor Novo", "Kincam", "Saco", "5")]),
                ],
                placa="ETU-6H22",
                data_carga="01/12/2026",
                **kwargs,
            )
        ]
    )


# ── Análise do PDF ───────────────────────────────────────────────────────────


def test_analise_vincula_cadastros_pelo_nome_ignorando_acento_caixa_e_plural(db_session, cadastros):
    preview = FreteImportService(db_session).analisar(_pdf())

    primeira, segunda, agata, _ = preview.linhas
    assert (primeira.company_id, primeira.producer_id, primeira.product_id, primeira.package_type_id) == (
        cadastros["ap"].id,
        cadastros["leticia"].id,
        cadastros["jaca"].id,
        cadastros["caixa"].id,
    )
    assert segunda.package_type_id == cadastros["caixeta"].id
    # "AGATA" é o nome fantasia; "Jose" sem acento casa com "José".
    assert (agata.company_id, agata.producer_id) == (cadastros["agata"].id, cadastros["jose"].id)


def test_analise_deixa_sem_vinculo_o_que_nao_existe_no_cadastro(db_session, cadastros):
    desconhecida = FreteImportService(db_session).analisar(_pdf()).linhas[-1]

    assert (desconhecida.firma, desconhecida.produtor) == ("Firma Desconhecida", "Produtor Novo")
    assert desconhecida.company_id is None
    assert desconhecida.producer_id is None
    assert desconhecida.product_id is None
    assert desconhecida.package_type_id is None


def test_analise_nao_vincula_nome_ambiguo(db_session, cadastros):
    db_session.add(Produtor(name="Leticia Batista"))  # mesmo nome normalizado de outro produtor
    db_session.commit()

    linha = FreteImportService(db_session).analisar(_pdf()).linhas[0]

    assert linha.producer_id is None


def test_analise_sugere_carga_pela_data_e_placa(db_session, cadastros):
    outra = Carga(load_date=date(2026, 12, 1), veiculo_id=_veiculo(db_session, plate="XYZ9A87").id)
    db_session.add(outra)
    db_session.commit()

    preview = FreteImportService(db_session).analisar(_pdf())

    assert preview.carga_sugerida_id == cadastros["carga"].id
    assert preview.data_carga == date(2026, 12, 1)
    assert preview.total_confere is True


def test_analise_sem_carga_correspondente_nao_sugere(db_session, cadastros):
    preview = FreteImportService(db_session).analisar(build_pdf([descarga_page(
        [("AGATA", [("Jose Sanches", "Acerola", "Caixetas", "11")])], data_carga="02/12/2026"
    )]))

    assert preview.carga_sugerida_id is None


# ── Importação ───────────────────────────────────────────────────────────────


def _linha(c, produtor, firma, produto, embalagem, quantidade):
    return LinhaImportacaoConfirmar(
        producer_id=c[produtor].id,
        company_id=c[firma].id,
        product_id=c[produto].id,
        package_type_id=c[embalagem].id if embalagem else None,
        quantity=quantidade,
    )


def test_importacao_cria_um_frete_por_produtor_e_firma_na_carga(db_session, cadastros):
    c = cadastros
    payload = ImportacaoPdfConfirmar(
        carga_id=c["carga"].id,
        linhas=[
            _linha(c, "leticia", "ap", "jaca", "caixa", 10),
            _linha(c, "leticia", "ap", "acerola", "caixeta", 18),
            _linha(c, "jose", "agata", "acerola", "caixeta", 11),
        ],
    )

    fretes = FreteImportService(db_session).importar(payload)

    assert len(fretes) == 2
    leticia = next(f for f in fretes if f.producer_id == c["leticia"].id)
    assert leticia.carga_id == c["carga"].id
    assert leticia.company_id == c["ap"].id
    assert [(i.product_id, float(i.quantity)) for i in leticia.items] == [
        (c["jaca"].id, 10.0),
        (c["acerola"].id, 18.0),
    ]
    assert float(leticia.base_amount) == 10 * 4 + 18 * 3
    assert float(leticia.packaging_amount) == 10 * 5 + 18 * 2


def test_importacao_respeita_embalagem_propria_do_produtor(db_session, cadastros):
    c = cadastros
    payload = ImportacaoPdfConfirmar(
        carga_id=c["carga"].id, linhas=[_linha(c, "jose", "agata", "acerola", "caixeta", 11)]
    )

    (frete,) = FreteImportService(db_session).importar(payload)

    assert frete.own_packaging is True
    assert float(frete.packaging_amount) == 0


def test_importacao_sem_embalagem_cria_frete_sem_custo_de_embalagem(db_session, cadastros):
    c = cadastros
    payload = ImportacaoPdfConfirmar(
        carga_id=c["carga"].id, linhas=[_linha(c, "leticia", "ap", "acerola", None, 5)]
    )

    (frete,) = FreteImportService(db_session).importar(payload)

    assert frete.packages == []
    assert float(frete.total_amount) == 15


def test_importacao_gera_conta_da_firma_na_carga(db_session, cadastros):
    c = cadastros
    payload = ImportacaoPdfConfirmar(
        carga_id=c["carga"].id,
        linhas=[
            _linha(c, "leticia", "ap", "acerola", None, 10),
            _linha(c, "jose", "ap", "acerola", None, 5),
        ],
    )

    FreteImportService(db_session).importar(payload)

    conta = db_session.scalar(select(ContaFirma).where(ContaFirma.firma_id == c["ap"].id))
    assert float(conta.valor_total) == 45
    assert conta.carga_id == c["carga"].id


def test_importacao_em_carga_que_ja_tem_fretes_e_recusada(db_session, cadastros):
    c = cadastros
    payload = ImportacaoPdfConfirmar(
        carga_id=c["carga"].id, linhas=[_linha(c, "leticia", "ap", "acerola", None, 5)]
    )
    service = FreteImportService(db_session)
    service.importar(payload)

    with pytest.raises(CargaJaPossuiFretes):
        service.importar(payload)

    assert len(db_session.scalars(select(Frete)).all()) == 1


def test_importacao_em_carga_inexistente_e_recusada(db_session, cadastros):
    c = cadastros
    payload = ImportacaoPdfConfirmar(carga_id=9999, linhas=[_linha(c, "leticia", "ap", "acerola", None, 5)])

    with pytest.raises(ImportacaoInvalida):
        FreteImportService(db_session).importar(payload)


def test_importacao_e_tudo_ou_nada(db_session, cadastros):
    c = cadastros
    sem_tarifa = Produto(name="Kincam")
    db_session.add(sem_tarifa)
    db_session.commit()
    payload = ImportacaoPdfConfirmar(
        carga_id=c["carga"].id,
        linhas=[
            _linha(c, "leticia", "ap", "acerola", None, 5),
            LinhaImportacaoConfirmar(
                producer_id=c["jose"].id, company_id=c["agata"].id, product_id=sem_tarifa.id, quantity=3
            ),
        ],
    )

    with pytest.raises(ImportacaoInvalida):
        FreteImportService(db_session).importar(payload)

    assert db_session.scalars(select(Frete)).all() == []
    assert db_session.scalars(select(ContaFirma)).all() == []


def test_importacao_usa_preco_da_lista_do_produtor_antes_da_tarifa_padrao(db_session, cadastros):
    from app.models.company_product_price import CompanyProductPrice

    c = cadastros
    db_session.add(CompanyProductPrice(producer_id=c["leticia"].id, product_id=c["acerola"].id, unit_price=7))
    db_session.commit()
    payload = ImportacaoPdfConfirmar(
        carga_id=c["carga"].id,
        linhas=[
            _linha(c, "leticia", "ap", "acerola", "caixeta", 10),  # lista de preços: 7
            _linha(c, "leticia", "ap", "jaca", "caixa", 2),  # sem lista: tarifa padrão 4
        ],
    )

    (frete,) = FreteImportService(db_session).importar(payload)

    assert [float(item.unit_rate) for item in frete.items] == [7.0, 4.0]
    assert float(frete.base_amount) == 10 * 7 + 2 * 4
    # Embalagem pelo preço padrão do cadastro de embalagens.
    assert [(p.package_type_id, float(p.unit_price)) for p in frete.packages] == [
        (c["caixeta"].id, 2.0),
        (c["caixa"].id, 5.0),
    ]


def test_item_importado_usa_a_embalagem_como_unidade(db_session, cadastros):
    c = cadastros
    payload = ImportacaoPdfConfirmar(
        carga_id=c["carga"].id,
        linhas=[
            _linha(c, "leticia", "ap", "acerola", "caixeta", 10),
            _linha(c, "leticia", "ap", "jaca", None, 2),
        ],
    )

    (frete,) = FreteImportService(db_session).importar(payload)

    assert [item.unit for item in frete.items] == ["Caixeta", "caixa"]


# ── Emissão de nota ──────────────────────────────────────────────────────────


@pytest.fixture()
def servico_nota(db_session):
    from app.models.service import Service

    servico = Service(name="Emissão de nota", unit_price=1.5)
    db_session.add(servico)
    db_session.commit()
    return servico


def test_frete_marcado_com_nota_cobra_o_servico_de_emissao(db_session, cadastros, servico_nota):
    c = cadastros
    payload = ImportacaoPdfConfirmar(
        carga_id=c["carga"].id,
        servico_nota_id=servico_nota.id,
        fretes_com_nota=[FreteComNota(producer_id=c["leticia"].id, company_id=c["ap"].id)],
        linhas=[
            _linha(c, "leticia", "ap", "acerola", None, 10),
            _linha(c, "leticia", "ap", "jaca", None, 2),
            _linha(c, "jose", "agata", "acerola", None, 5),
        ],
    )

    fretes = FreteImportService(db_session).importar(payload)

    com_nota = next(f for f in fretes if f.producer_id == c["leticia"].id)
    sem_nota = next(f for f in fretes if f.producer_id == c["jose"].id)
    assert [item.service_ids for item in com_nota.items] == [[servico_nota.id], [servico_nota.id]]
    assert float(com_nota.service_amount) == (10 + 2) * 1.5
    assert float(com_nota.total_amount) == 10 * 3 + 2 * 4 + (10 + 2) * 1.5
    assert [item.service_ids for item in sem_nota.items] == [[]]
    assert float(sem_nota.service_amount) == 0


def test_sem_marcacao_nenhum_frete_cobra_nota(db_session, cadastros, servico_nota):
    c = cadastros
    payload = ImportacaoPdfConfirmar(
        carga_id=c["carga"].id,
        servico_nota_id=servico_nota.id,
        linhas=[_linha(c, "leticia", "ap", "acerola", None, 10)],
    )

    (frete,) = FreteImportService(db_session).importar(payload)

    assert float(frete.service_amount) == 0


def test_frete_com_nota_exige_servico_de_nota():
    with pytest.raises(ValueError):
        ImportacaoPdfConfirmar(
            carga_id=1,
            fretes_com_nota=[FreteComNota(producer_id=1, company_id=1)],
            linhas=[LinhaImportacaoConfirmar(producer_id=1, company_id=1, product_id=1, quantity=1)],
        )


def test_servico_de_nota_inativo_recusa_a_importacao(db_session, cadastros, servico_nota):
    c = cadastros
    servico_nota.is_active = False
    db_session.commit()
    payload = ImportacaoPdfConfirmar(
        carga_id=c["carga"].id,
        servico_nota_id=servico_nota.id,
        fretes_com_nota=[FreteComNota(producer_id=c["leticia"].id, company_id=c["ap"].id)],
        linhas=[_linha(c, "leticia", "ap", "acerola", None, 10)],
    )

    with pytest.raises(ImportacaoInvalida):
        FreteImportService(db_session).importar(payload)

    assert db_session.scalars(select(Frete)).all() == []

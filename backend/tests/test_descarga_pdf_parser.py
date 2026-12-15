from datetime import date
from decimal import Decimal

import pytest

from app.services.descarga_pdf_parser import (
    LinhaDescarga,
    RelatorioDescargaInvalido,
    parse_relatorio_descarga,
)
from tests.pdf_builder import build_pdf, descarga_page


def test_le_cabecalho_e_linhas_de_cada_firma():
    pdf = build_pdf(
        [
            descarga_page(
                [
                    (
                        "A.P. Com. Agricola Ltda mod.251/252",
                        [
                            ("Leticia Teste", "Jaca", "Caixas", "10"),
                            ("Leticia Teste", "Acerola", "Caixetas", "18"),
                        ],
                    ),
                    ("Canelas", [("José Carlos Teste", "Maracujá", "Caixa Papelão Mrcj", "35")]),
                ],
                placa="ETU6H22",
                motorista="FRETEIRO TESTE",
                data_carga="01/12/2026",
                total="63",
            )
        ]
    )

    relatorio = parse_relatorio_descarga(pdf)

    assert relatorio.placa == "ETU6H22"
    assert relatorio.motorista == "FRETEIRO TESTE"
    assert relatorio.data_carga == date(2026, 12, 1)
    assert relatorio.linhas == [
        LinhaDescarga("A.P. Com. Agricola Ltda mod.251/252", "Leticia Teste", "Jaca", "Caixas", Decimal("10")),
        LinhaDescarga("A.P. Com. Agricola Ltda mod.251/252", "Leticia Teste", "Acerola", "Caixetas", Decimal("18")),
        LinhaDescarga("Canelas", "José Carlos Teste", "Maracujá", "Caixa Papelão Mrcj", Decimal("35")),
    ]
    assert relatorio.total == Decimal("63")
    assert relatorio.total_confere is True


def test_le_produto_com_parenteses_e_varias_paginas():
    pdf = build_pdf(
        [
            descarga_page([("Jacare", [("WILLIAM TESTE", "Pimenta Ardida(biquinho)", "Caixa Papelão Mrcj", "40")])]),
            descarga_page([("Vip", [("Leticia Teste", "Acerola", "Caixetas", "1.063")])], total="1103"),
        ]
    )

    relatorio = parse_relatorio_descarga(pdf)

    assert [(linha.firma, linha.produto, linha.quantidade) for linha in relatorio.linhas] == [
        ("Jacare", "Pimenta Ardida(biquinho)", Decimal("40")),
        ("Vip", "Acerola", Decimal("1063")),
    ]
    assert relatorio.total_confere is True


def test_total_divergente_e_sinalizado():
    pdf = build_pdf([descarga_page([("Vip", [("Leticia Teste", "Acerola", "Caixetas", "100")])], total="101")])

    relatorio = parse_relatorio_descarga(pdf)

    assert relatorio.total == Decimal("101")
    assert relatorio.total_confere is False


def test_normaliza_espacos_repetidos_nos_nomes():
    pdf = build_pdf([descarga_page([("Victori   Com.  de Frutas", [("ROSA  MARIA", "Acerola", "Caixetas", "45")])])])

    linha = parse_relatorio_descarga(pdf).linhas[0]

    assert (linha.firma, linha.produtor) == ("Victori Com. de Frutas", "ROSA MARIA")


def test_arquivo_que_nao_e_pdf_e_rejeitado():
    with pytest.raises(RelatorioDescargaInvalido):
        parse_relatorio_descarga(b"isto nao e um pdf")


def test_pdf_sem_linhas_de_descarga_e_rejeitado():
    pdf = build_pdf([[(22, 20, "Outro relatório qualquer")]])

    with pytest.raises(RelatorioDescargaInvalido):
        parse_relatorio_descarga(pdf)

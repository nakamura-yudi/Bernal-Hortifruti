"""Leitura do "Relatório de Descarga" (PDF emitido pelo sistema da transportadora).

O relatório traz, por firma ("Empresa:"), uma tabela com as colunas Produtor,
Produto, Embalagem e Quantidade. A extração de texto corrida embaralha as
colunas, por isso cada palavra é atribuída à coluna cujo cabeçalho está mais
próximo na horizontal.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import pdfplumber
from pdfminer.pdfparser import PDFSyntaxError
from pdfplumber.utils.exceptions import PdfminerException

COLUNAS = ("Produtor", "Produto", "Embalagem", "Quantidade")
TOLERANCIA_LINHA = 3.0

_RE_PLACA = re.compile(r"Placa:\s*(\S+)")
_RE_MOTORISTA = re.compile(r"Motorista:\s*(.+)")
_RE_DATA_CARGA = re.compile(r"Carga:\s*(\d{2}/\d{2}/\d{4})")
_RE_EMPRESA = re.compile(r"^Empresa:\s*(.+)$")
_RE_TOTAL = re.compile(r"^Total:\s*([\d.,]+)$")


class RelatorioDescargaInvalido(Exception):
    """O arquivo não é um Relatório de Descarga legível."""


@dataclass(frozen=True)
class LinhaDescarga:
    firma: str
    produtor: str
    produto: str
    embalagem: str
    quantidade: Decimal


@dataclass
class RelatorioDescarga:
    placa: str | None = None
    motorista: str | None = None
    data_carga: date | None = None
    total: Decimal | None = None
    linhas: list[LinhaDescarga] = field(default_factory=list)

    @property
    def soma_linhas(self) -> Decimal:
        return sum((linha.quantidade for linha in self.linhas), Decimal("0"))

    @property
    def total_confere(self) -> bool:
        return self.total is None or self.total == self.soma_linhas


def _limpar(texto: str) -> str:
    return " ".join(texto.split())


def _numero(texto: str) -> Decimal | None:
    # Formato brasileiro: "1.063" ou "1.063,50".
    normalizado = texto.strip().replace(".", "").replace(",", ".")
    try:
        return Decimal(normalizado)
    except InvalidOperation:
        return None


def _agrupar_linhas(palavras: list[dict]) -> list[list[dict]]:
    linhas: list[list[dict]] = []
    for palavra in sorted(palavras, key=lambda p: (p["top"], p["x0"])):
        if linhas and abs(linhas[-1][0]["top"] - palavra["top"]) <= TOLERANCIA_LINHA:
            linhas[-1].append(palavra)
        else:
            linhas.append([palavra])
    return [sorted(linha, key=lambda p: p["x0"]) for linha in linhas]


def _centro(palavra: dict) -> float:
    return (palavra["x0"] + palavra["x1"]) / 2


def _ler_paginas(conteudo: bytes) -> list[list[list[dict]]]:
    try:
        with pdfplumber.open(io.BytesIO(conteudo)) as pdf:
            return [
                _agrupar_linhas(pagina.extract_words(keep_blank_chars=True, x_tolerance=3))
                for pagina in pdf.pages
            ]
    except (PdfminerException, PDFSyntaxError) as exc:
        raise RelatorioDescargaInvalido("Arquivo PDF inválido ou corrompido.") from exc


def parse_relatorio_descarga(conteudo: bytes) -> RelatorioDescarga:
    relatorio = RelatorioDescarga()
    firma: str | None = None
    centros: dict[str, float] | None = None

    for linhas in _ler_paginas(conteudo):
        for palavras in linhas:
            textos = [_limpar(p["text"]) for p in palavras]
            texto = " ".join(textos)

            if relatorio.placa is None and (achado := _RE_PLACA.search(texto)):
                relatorio.placa = achado.group(1)
            if relatorio.motorista is None and (achado := _RE_MOTORISTA.search(texto)):
                relatorio.motorista = _limpar(achado.group(1))
            if relatorio.data_carga is None and (achado := _RE_DATA_CARGA.search(texto)):
                relatorio.data_carga = datetime.strptime(achado.group(1), "%d/%m/%Y").date()

            if achado := _RE_EMPRESA.match(texto):
                firma = _limpar(achado.group(1))
                continue
            if achado := _RE_TOTAL.match(texto):
                relatorio.total = _numero(achado.group(1))
                continue
            if set(COLUNAS) <= set(textos):
                centros = {p["text"].strip(): _centro(p) for p in palavras}
                continue
            if firma is None or centros is None:
                continue

            celulas: dict[str, list[str]] = {}
            for palavra, valor in zip(palavras, textos):
                coluna = min(COLUNAS, key=lambda nome: abs(centros[nome] - _centro(palavra)))
                celulas.setdefault(coluna, []).append(valor)
            if set(celulas) != set(COLUNAS):
                continue  # SubTotal, rodapé e demais linhas que não são da tabela
            quantidade = _numero(" ".join(celulas["Quantidade"]))
            if quantidade is None:
                continue
            relatorio.linhas.append(
                LinhaDescarga(
                    firma=firma,
                    produtor=" ".join(celulas["Produtor"]),
                    produto=" ".join(celulas["Produto"]),
                    embalagem=" ".join(celulas["Embalagem"]),
                    quantidade=quantidade,
                )
            )

    if not relatorio.linhas:
        raise RelatorioDescargaInvalido("Nenhuma linha de descarga encontrada no PDF.")
    return relatorio

"""Importação de fretes a partir do PDF "Relatório de Descarga"."""

from __future__ import annotations

import logging
import re
import unicodedata
from collections import defaultdict
from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.carga import Carga
from app.models.embalagem import Embalagem
from app.models.firma import Firma
from app.models.frete import Frete
from app.models.produto import Produto
from app.models.produtor import Produtor
from app.models.veiculo import Veiculo
from app.schemas.frete import FreightItemCreate, FreightPackageItemCreate, FreteCreate
from app.schemas.frete_import import (
    ImportacaoPdfConfirmar,
    ImportacaoPdfPreview,
    LinhaImportacaoPreview,
)
from app.services.descarga_pdf_parser import parse_relatorio_descarga
from app.services.frete_service import FreteService

logger = logging.getLogger(__name__)


class ImportacaoInvalida(Exception):
    """Os dados da importação não podem gerar fretes."""


class CargaJaPossuiFretes(Exception):
    """A carga já tem fretes; importar de novo duplicaria os lançamentos."""


def _normalizar(texto: str | None) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", sem_acento.upper()).split())


def _singular(chave: str) -> str:
    return " ".join(palavra[:-1] if len(palavra) > 3 and palavra.endswith("S") else palavra for palavra in chave.split())


class _Indice:
    """Encontra o cadastro pelo nome do PDF; devolve None se não houver ou se for ambíguo."""

    def __init__(self, cadastros: Iterable[tuple[int, list[str | None]]]) -> None:
        self._por_chave: dict[str, set[int]] = defaultdict(set)
        self._por_singular: dict[str, set[int]] = defaultdict(set)
        for cadastro_id, nomes in cadastros:
            for nome in nomes:
                chave = _normalizar(nome)
                if chave:
                    self._por_chave[chave].add(cadastro_id)
                    self._por_singular[_singular(chave)].add(cadastro_id)

    def buscar(self, nome: str) -> int | None:
        chave = _normalizar(nome)
        for candidatos in (self._por_chave.get(chave), self._por_singular.get(_singular(chave))):
            if candidatos:
                return next(iter(candidatos)) if len(candidatos) == 1 else None
        return None


class FreteImportService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def _indice(self, modelo, *colunas: str) -> _Indice:
        return _Indice(
            (item.id, [getattr(item, coluna) for coluna in colunas])
            for item in self.session.scalars(select(modelo))
        )

    def _carga_sugerida(self, data_carga, placa: str | None) -> int | None:
        if data_carga is None:
            return None
        cargas = self.session.execute(
            select(Carga.id, Veiculo.plate).join(Veiculo).where(Carga.load_date == data_carga)
        ).all()
        placa_pdf = _normalizar(placa).replace(" ", "")
        mesma_placa = [
            carga_id
            for carga_id, plate in cargas
            if placa_pdf and _normalizar(plate).replace(" ", "") == placa_pdf
        ]
        if len(mesma_placa) == 1:
            return mesma_placa[0]
        return cargas[0][0] if len(cargas) == 1 else None

    def analisar(self, conteudo_pdf: bytes) -> ImportacaoPdfPreview:
        relatorio = parse_relatorio_descarga(conteudo_pdf)
        firmas = self._indice(Firma, "name", "trade_name")
        produtores = self._indice(Produtor, "name", "trade_name")
        produtos = self._indice(Produto, "name")
        embalagens = self._indice(Embalagem, "name")

        return ImportacaoPdfPreview(
            placa=relatorio.placa,
            motorista=relatorio.motorista,
            data_carga=relatorio.data_carga,
            total=float(relatorio.total) if relatorio.total is not None else None,
            soma_linhas=float(relatorio.soma_linhas),
            total_confere=relatorio.total_confere,
            carga_sugerida_id=self._carga_sugerida(relatorio.data_carga, relatorio.placa),
            linhas=[
                LinhaImportacaoPreview(
                    firma=linha.firma,
                    produtor=linha.produtor,
                    produto=linha.produto,
                    embalagem=linha.embalagem,
                    quantidade=float(linha.quantidade),
                    company_id=firmas.buscar(linha.firma),
                    producer_id=produtores.buscar(linha.produtor),
                    product_id=produtos.buscar(linha.produto),
                    package_type_id=embalagens.buscar(linha.embalagem),
                )
                for linha in relatorio.linhas
            ],
        )

    def _unidade(self, package_type_id: int | None) -> str:
        # Mesma convenção do formulário de frete: a unidade do item é o nome da embalagem.
        embalagem = self.session.get(Embalagem, package_type_id) if package_type_id else None
        return embalagem.name if embalagem else "caixa"

    def importar(self, payload: ImportacaoPdfConfirmar) -> list[Frete]:
        if not self.session.get(Carga, payload.carga_id):
            raise ImportacaoInvalida(f"Carga não encontrada: {payload.carga_id}")
        if self.session.scalar(select(Frete.id).where(Frete.carga_id == payload.carga_id).limit(1)):
            raise CargaJaPossuiFretes(
                f"A carga #{payload.carga_id} já possui fretes lançados. "
                "Exclua-os antes de importar o PDF novamente."
            )

        grupos: dict[tuple[int, int], list] = defaultdict(list)
        for linha in payload.linhas:
            grupos[(linha.producer_id, linha.company_id)].append(linha)

        com_nota = {(frete.producer_id, frete.company_id) for frete in payload.fretes_com_nota}
        frete_service = FreteService(self.session)
        fretes: list[Frete] = []
        try:
            for (producer_id, company_id), linhas in grupos.items():
                produtor = self.session.get(Produtor, producer_id)
                own_packaging = bool(produtor and produtor.uses_own_packaging)
                servicos = (
                    [payload.servico_nota_id] if (producer_id, company_id) in com_nota else []
                )
                fretes.append(
                    frete_service.build_frete(
                        FreteCreate(
                            producer_id=producer_id,
                            company_id=company_id,
                            carga_id=payload.carga_id,
                            items=[
                                FreightItemCreate(
                                    product_id=linha.product_id,
                                    quantity=linha.quantity,
                                    unit=self._unidade(linha.package_type_id),
                                    service_ids=servicos,
                                )
                                for linha in linhas
                            ],
                            packages=[
                                FreightPackageItemCreate(
                                    package_type_id=linha.package_type_id,
                                    quantity=linha.quantity,
                                    own_packaging=own_packaging,
                                )
                                for linha in linhas
                                if linha.package_type_id is not None
                            ],
                        )
                    )
                )
            for company_id in {company_id for _, company_id in grupos}:
                frete_service.sync_conta_firma(payload.carga_id, company_id)
        except ValueError as exc:
            self.session.rollback()
            logger.warning("Importação de fretes da carga %s recusada: %s", payload.carga_id, exc)
            raise ImportacaoInvalida(str(exc)) from exc

        self.session.commit()
        for frete in fretes:
            self.session.refresh(frete)
        logger.info("Importados %s fretes do PDF na carga %s", len(fretes), payload.carga_id)
        return fretes

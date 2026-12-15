from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class LinhaImportacaoPreview(BaseModel):
    """Linha lida do PDF, com os cadastros encontrados (None quando não houver vínculo)."""

    firma: str
    produtor: str
    produto: str
    embalagem: str
    quantidade: float
    company_id: int | None = None
    producer_id: int | None = None
    product_id: int | None = None
    package_type_id: int | None = None


class ImportacaoPdfPreview(BaseModel):
    placa: str | None = None
    motorista: str | None = None
    data_carga: date | None = None
    total: float | None = None
    soma_linhas: float
    total_confere: bool
    carga_sugerida_id: int | None = None
    linhas: list[LinhaImportacaoPreview]


class LinhaImportacaoConfirmar(BaseModel):
    company_id: int
    producer_id: int
    product_id: int
    package_type_id: int | None = None
    quantity: float = Field(gt=0)


class ImportacaoPdfConfirmar(BaseModel):
    carga_id: int
    linhas: list[LinhaImportacaoConfirmar] = Field(min_length=1)


class ImportacaoPdfResultado(BaseModel):
    fretes_criados: int
    frete_ids: list[int]

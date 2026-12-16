from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, model_validator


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


class FreteComNota(BaseModel):
    """Frete (produtor + firma) que teve emissão de nota e paga o serviço de nota."""

    producer_id: int
    company_id: int


class ImportacaoPdfConfirmar(BaseModel):
    carga_id: int
    linhas: list[LinhaImportacaoConfirmar] = Field(min_length=1)
    servico_nota_id: int | None = None
    fretes_com_nota: list[FreteComNota] = []

    @model_validator(mode="after")
    def _nota_exige_servico(self) -> "ImportacaoPdfConfirmar":
        if self.fretes_com_nota and self.servico_nota_id is None:
            raise ValueError("Informe o serviço de emissão de nota para os fretes marcados com nota")
        return self


class ImportacaoPdfResultado(BaseModel):
    fretes_criados: int
    frete_ids: list[int]

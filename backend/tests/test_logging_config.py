import logging

from app.core.config import Settings
from app.core.logging import configure_logging


def test_bibliotecas_de_pdf_nao_poluem_o_log_em_desenvolvimento(monkeypatch):
    # O pdfminer emite dezenas de milhares de linhas DEBUG por PDF, deixando a leitura lenta.
    monkeypatch.setattr(configure_logging, "_configured", False, raising=False)

    configure_logging(Settings(environment="development"))

    assert logging.getLogger("app").getEffectiveLevel() == logging.DEBUG
    assert logging.getLogger("pdfminer").getEffectiveLevel() >= logging.WARNING

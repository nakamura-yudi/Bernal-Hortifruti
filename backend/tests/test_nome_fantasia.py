import pytest

from app.models.firma import Firma
from app.models.produtor import Produtor
from app.schemas.firma import FirmaCreate, FirmaRead
from app.schemas.produtor import ProdutorCreate, ProdutorRead

CASES = [(Produtor, ProdutorCreate, ProdutorRead), (Firma, FirmaCreate, FirmaRead)]


@pytest.mark.parametrize("model, create_schema, _read", CASES)
def test_nome_fantasia_e_opcional(model, create_schema, _read):
    assert create_schema(name="Razão Social Ltda").trade_name is None


@pytest.mark.parametrize("model, _create, read_schema", CASES)
def test_nome_fantasia_e_persistido_e_exposto(db_session, model, _create, read_schema):
    item = model(name="Razão Social Ltda", trade_name="Sítio Boa Vista")
    db_session.add(item)
    db_session.flush()
    db_session.refresh(item)

    assert read_schema.model_validate(item).trade_name == "Sítio Boa Vista"

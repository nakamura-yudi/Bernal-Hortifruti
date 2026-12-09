from app.models.company_product_price import CompanyProductPrice
from app.models.produto import Produto
from app.models.produtor import Produtor
from app.schemas.company_product_price import CompanyProductPriceCreate, CompanyProductPriceRead


def test_preco_e_cadastrado_so_com_produtor_produto_e_valor():
    payload = CompanyProductPriceCreate(producer_id=1, product_id=2, unit_price=5)

    assert payload.model_dump() == {"producer_id": 1, "product_id": 2, "unit_price": 5}


def test_lista_de_precos_nao_expoe_embalagem(db_session):
    produtor = Produtor(name="Produtor X")
    produto = Produto(name="Tomate")
    db_session.add_all([produtor, produto])
    db_session.flush()
    price = CompanyProductPrice(producer_id=produtor.id, product_id=produto.id, unit_price=5)
    db_session.add(price)
    db_session.flush()
    db_session.refresh(price)

    data = CompanyProductPriceRead.model_validate(price).model_dump()

    assert "unit" not in data

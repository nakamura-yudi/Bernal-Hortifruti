from app.models.produtor import Produtor
from app.schemas.produtor import ProdutorCreate, ProdutorRead


def test_produtor_nao_usa_embalagem_propria_por_padrao():
    payload = ProdutorCreate(name="Produtor X")

    assert payload.uses_own_packaging is False


def test_flag_de_embalagem_propria_e_persistida_e_exposta(db_session):
    produtor = Produtor(name="Produtor X", uses_own_packaging=True)
    db_session.add(produtor)
    db_session.flush()
    db_session.refresh(produtor)

    data = ProdutorRead.model_validate(produtor).model_dump()

    assert data["uses_own_packaging"] is True


def test_produtor_salvo_sem_flag_fica_sem_embalagem_propria(db_session):
    produtor = Produtor(name="Produtor Y")
    db_session.add(produtor)
    db_session.flush()
    db_session.refresh(produtor)

    assert produtor.uses_own_packaging is False

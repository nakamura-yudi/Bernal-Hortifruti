from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.api.dependencies import get_current_user, get_db
from app.main import app
from app.middlewares import audit
from app.models.carga import Carga
from app.models.firma import Firma
from app.models.frete import FreightServiceRate
from app.models.permission import Permission
from app.models.produto import Produto
from app.models.produtor import Produtor
from app.models.role import Role
from app.models.user import User
from app.models.veiculo import Veiculo
from tests.pdf_builder import build_pdf, descarga_page

ANALISAR = "/api/v1/fretes/importacao-pdf/analisar"
IMPORTAR = "/api/v1/fretes/importacao-pdf"


def _user(db_session, email, role_name=None, permissions=()):
    user = User(name=email, email=email, password_hash="x")
    if role_name:
        role = Role(name=role_name)
        role.permissions = [Permission(name=name) for name in permissions]
        user.roles = [role]
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture()
def client_as(db_session, monkeypatch):
    monkeypatch.setattr(audit, "SessionLocal", sessionmaker(bind=db_session.get_bind()))

    def _client(user):
        app.dependency_overrides[get_db] = lambda: db_session
        app.dependency_overrides[get_current_user] = lambda: user
        return TestClient(app, base_url="http://localhost")

    yield _client
    app.dependency_overrides.clear()


def _pdf_file():
    pdf = build_pdf([descarga_page([("AGATA", [("José Sanches", "Acerola", "Caixetas", "11")])])])
    return {"file": ("descarga.pdf", pdf, "application/pdf")}


@pytest.fixture()
def cadastro(db_session):
    produtor = Produtor(name="José Sanches")
    firma = Firma(name="AGATA")
    produto = Produto(name="Acerola")
    veiculo = Veiculo(plate="ABC1D23", model="Atego", brand="MB", year=2021, type="caminhao")
    db_session.add_all([produtor, firma, produto, veiculo])
    db_session.flush()
    db_session.add(FreightServiceRate(product_id=produto.id, rate_per_unit=3))
    carga = Carga(load_date=date(2026, 12, 1), veiculo_id=veiculo.id)
    db_session.add(carga)
    db_session.commit()
    return {"produtor": produtor, "firma": firma, "produto": produto, "carga": carga}


def _payload(c):
    return {
        "carga_id": c["carga"].id,
        "linhas": [
            {
                "producer_id": c["produtor"].id,
                "company_id": c["firma"].id,
                "product_id": c["produto"].id,
                "quantity": 11,
            }
        ],
    }


def test_analisa_pdf_e_vincula_cadastros(db_session, client_as, cadastro):
    client = client_as(_user(db_session, "op@x.com", "OPERADOR_FRETE", ["freight:create"]))

    response = client.post(ANALISAR, files=_pdf_file())

    assert response.status_code == 200
    body = response.json()
    assert body["carga_sugerida_id"] == cadastro["carga"].id
    assert body["linhas"][0]["producer_id"] == cadastro["produtor"].id
    assert body["linhas"][0]["company_id"] == cadastro["firma"].id


def test_arquivo_invalido_retorna_400(db_session, client_as, cadastro):
    client = client_as(_user(db_session, "op@x.com", "OPERADOR_FRETE", ["freight:create"]))

    response = client.post(ANALISAR, files={"file": ("x.pdf", b"nao e pdf", "application/pdf")})

    assert response.status_code == 400


def test_importa_e_retorna_fretes_criados(db_session, client_as, cadastro):
    client = client_as(_user(db_session, "op@x.com", "OPERADOR_FRETE", ["freight:create"]))

    response = client.post(IMPORTAR, json=_payload(cadastro))

    assert response.status_code == 201
    assert response.json()["fretes_criados"] == 1


def test_importar_duas_vezes_na_mesma_carga_retorna_409(db_session, client_as, cadastro):
    client = client_as(_user(db_session, "op@x.com", "OPERADOR_FRETE", ["freight:create"]))
    client.post(IMPORTAR, json=_payload(cadastro))

    response = client.post(IMPORTAR, json=_payload(cadastro))

    assert response.status_code == 409


def test_importar_produto_sem_tarifa_retorna_400(db_session, client_as, cadastro):
    client = client_as(_user(db_session, "op@x.com", "OPERADOR_FRETE", ["freight:create"]))
    sem_tarifa = Produto(name="Kincam")
    db_session.add(sem_tarifa)
    db_session.commit()
    payload = _payload(cadastro)
    payload["linhas"][0]["product_id"] = sem_tarifa.id

    assert client.post(IMPORTAR, json=payload).status_code == 400


def test_usuario_sem_freight_create_e_bloqueado(db_session, client_as, cadastro):
    client = client_as(_user(db_session, "leitor@x.com", "LEITOR_FRETE", ["freight:view"]))

    assert client.post(ANALISAR, files=_pdf_file()).status_code == 403
    assert client.post(IMPORTAR, json=_payload(cadastro)).status_code == 403


def test_usuario_sem_perfil_e_bloqueado(db_session, client_as, cadastro):
    client = client_as(_user(db_session, "semperfil@x.com"))

    assert client.post(ANALISAR, files=_pdf_file()).status_code == 403
    assert client.post(IMPORTAR, json=_payload(cadastro)).status_code == 403


def test_frete_com_nota_sem_servico_de_nota_retorna_422(db_session, client_as, cadastro):
    client = client_as(_user(db_session, "op@x.com", "OPERADOR_FRETE", ["freight:create"]))
    payload = _payload(cadastro)
    payload["fretes_com_nota"] = [
        {"producer_id": cadastro["produtor"].id, "company_id": cadastro["firma"].id}
    ]

    assert client.post(IMPORTAR, json=payload).status_code == 422

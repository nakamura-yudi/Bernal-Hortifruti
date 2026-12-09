import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user, get_db
from app.main import app
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User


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
def client_as(db_session):
    def _client(user):
        app.dependency_overrides[get_db] = lambda: db_session
        app.dependency_overrides[get_current_user] = lambda: user
        return TestClient(app, base_url="http://localhost")

    yield _client
    app.dependency_overrides.clear()


def test_usuario_com_diesel_view_lista_tanques(db_session, client_as):
    client = client_as(_user(db_session, "op@x.com", "OPERADOR_TESTE", ["diesel:view"]))

    assert client.get("/api/v1/tanques-diesel").status_code == 200
    assert client.get("/api/v1/abastecimentos").status_code == 200
    assert client.get("/api/v1/abastecimentos/consumo").status_code == 200


def test_usuario_sem_diesel_view_e_bloqueado(db_session, client_as):
    client = client_as(_user(db_session, "fin@x.com", "FIN_TESTE", ["freight:view"]))

    assert client.get("/api/v1/tanques-diesel").status_code == 403
    assert client.get("/api/v1/entradas-diesel").status_code == 403
    assert client.get("/api/v1/abastecimentos").status_code == 403


def test_usuario_sem_perfil_e_bloqueado(db_session, client_as):
    client = client_as(_user(db_session, "semperfil@x.com"))

    assert client.get("/api/v1/tanques-diesel").status_code == 403


def test_diesel_view_nao_permite_registrar(db_session, client_as):
    client = client_as(_user(db_session, "leitor@x.com", "LEITOR_TESTE", ["diesel:view"]))

    payload = {"name": "Tanque", "capacity_liters": 1000}
    assert client.post("/api/v1/tanques-diesel", json=payload).status_code == 403
    assert client.delete("/api/v1/abastecimentos/1").status_code == 403


def test_admin_acessa_diesel(db_session, client_as):
    client = client_as(_user(db_session, "admin@x.com", "ADMIN"))

    assert client.get("/api/v1/entradas-diesel").status_code == 200


def test_fluxo_completo_pela_api(db_session, client_as, monkeypatch):
    from sqlalchemy.orm import sessionmaker

    from app.middlewares import audit
    from app.models.veiculo import Veiculo

    # Audit logs of successful writes go to the test database, not the app database.
    monkeypatch.setattr(audit, "SessionLocal", sessionmaker(bind=db_session.get_bind()))
    veiculo = Veiculo(plate="XYZ9A87", model="Atego", brand="MB", year=2021, type="caminhao", current_km=0, status="ativo")
    db_session.add(veiculo)
    db_session.commit()
    client = client_as(_user(db_session, "op2@x.com", "OPERADOR_FLUXO", ["diesel:view", "diesel:edit"]))

    tank = client.post("/api/v1/tanques-diesel", json={"name": "Patio", "capacity_liters": 5000})
    assert tank.status_code == 201
    tank_id = tank.json()["id"]
    entry = client.post(
        "/api/v1/entradas-diesel",
        json={"tank_id": tank_id, "entry_date": "2026-12-01", "liters": 1000, "unit_price": 6.1},
    )
    assert entry.status_code == 201
    for day, km, liters in [(2, 1000, 50), (5, 1500, 100)]:
        response = client.post(
            "/api/v1/abastecimentos",
            json={
                "tank_id": tank_id,
                "veiculo_id": veiculo.id,
                "fueling_date": f"2026-12-0{day}",
                "liters": liters,
                "odometer_km": km,
            },
        )
        assert response.status_code == 201
    too_much = client.post(
        "/api/v1/abastecimentos",
        json={"tank_id": tank_id, "veiculo_id": veiculo.id, "fueling_date": "2026-12-06", "liters": 851},
    )
    assert too_much.status_code == 400

    [summary] = client.get("/api/v1/tanques-diesel").json()
    assert summary["balance_liters"] == 850
    assert summary["average_price"] == 6.1
    [consumo] = client.get("/api/v1/abastecimentos/consumo").json()
    assert consumo["km_per_liter"] == 5.0
    assert client.delete(f"/api/v1/tanques-diesel/{tank_id}").status_code == 400

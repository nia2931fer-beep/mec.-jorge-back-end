"""Testes da API de serviços da oficina (banco em memória)."""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("bcrypt")
pytest.importorskip("httpx")
pytest.importorskip("multipart")

from tests.ajudantes import cadastrar, entrar, entrar_como_admin  # noqa: E402

FREIO = {"title": "Alinhamento", "description": "Alinhamento e balanceamento.",
         "details": "Ajustamos os ângulos das rodas.", "icon": "gauge"}
CAMPOS_PUBLICOS = {"id", "title", "description", "details", "icon"}


def criar(cliente, **mudancas):
    resposta = cliente.post("/services", json={**FREIO, **mudancas})
    assert resposta.status_code == 201
    return resposta.json()


@pytest.fixture
def admin(cliente):
    entrar_como_admin(cliente)
    return cliente


# ------------------------------ leitura pública ------------------------------
def test_lista_publica_e_array_puro_sem_o_campo_active(admin):
    criar(admin)
    corpo = admin.get("/services").json()
    assert isinstance(corpo, list) and set(corpo[0]) == CAMPOS_PUBLICOS


def test_lista_publica_sem_login_e_vazia(cliente):
    resposta = cliente.get("/services")
    assert resposta.status_code == 200 and resposta.json() == []


def test_detalhe_publico_devolve_os_detalhes(admin):
    novo = criar(admin)
    corpo = admin.get(f"/services/{novo['id']}").json()
    assert corpo["details"] == FREIO["details"] and set(corpo) == CAMPOS_PUBLICOS


def test_detalhe_de_id_inexistente_e_404(cliente):
    resposta = cliente.get("/services/999")
    assert resposta.status_code == 404 and resposta.json()["detail"] == "Serviço não encontrado."


# ------------------------------ cadastro ------------------------------
def test_cadastro_devolve_201_com_active_true(admin):
    assert criar(admin)["active"] is True


def test_cadastro_so_com_titulo_usa_padroes(admin):
    corpo = admin.post("/services", json={"title": "Pneus"}).json()
    assert corpo["icon"] == "wrench" and corpo["description"] == "" and corpo["details"] == ""


def test_cadastro_tira_espacos_das_pontas(admin):
    assert criar(admin, title="  Pneus  ")["title"] == "Pneus"


@pytest.mark.parametrize("corpo, trecho", [
    ({"title": "   "}, "título"),
    ({"title": "x" * 121}, "título"),
    ({"title": "Ok", "icon": "foguete"}, "ícone"),
    ({"title": "Ok", "description": "x" * 501}, "descrição"),
])
def test_cadastro_invalido_e_422_em_portugues(admin, corpo, trecho):
    resposta = admin.post("/services", json=corpo)
    assert resposta.status_code == 422
    assert trecho in resposta.json()["detail"].lower()


# ------------------------------ edição ------------------------------
def test_edicao_parcial_mantem_o_resto(admin):
    novo = criar(admin)
    corpo = admin.put(f"/services/{novo['id']}", json={"title": "Alinhamento 3D"}).json()
    assert corpo["title"] == "Alinhamento 3D" and corpo["details"] == FREIO["details"]


def test_edicao_de_id_inexistente_e_404(admin):
    assert admin.put("/services/999", json={"title": "x"}).status_code == 404


def test_edicao_com_icone_invalido_e_422(admin):
    novo = criar(admin)
    assert admin.put(f"/services/{novo['id']}", json={"icon": "nada"}).status_code == 422


def test_active_nulo_nao_esconde_o_servico(admin):
    novo = criar(admin)
    assert admin.put(f"/services/{novo['id']}", json={"active": None}).status_code in (200, 422)
    assert any(s["id"] == novo["id"] for s in admin.get("/services").json())


# ------------------------------ esconder e reativar ------------------------------
def test_delete_esconde_e_put_reativa(admin):
    novo = criar(admin)
    assert admin.delete(f"/services/{novo['id']}").status_code == 204
    assert admin.get("/services").json() == []
    assert admin.get(f"/services/{novo['id']}").status_code == 404  # escondido = inexistente
    todos = admin.get("/services/all").json()
    assert todos[0]["active"] is False  # o painel ainda enxerga
    assert admin.put(f"/services/{novo['id']}", json={"active": True}).json()["active"] is True
    assert len(admin.get("/services").json()) == 1


def test_delete_de_id_inexistente_e_404(admin):
    assert admin.delete("/services/999").status_code == 404


# ------------------------------ permissões ------------------------------
def test_rotas_de_admin_sem_login_dao_401(cliente):
    assert cliente.get("/services/all").status_code == 401
    assert cliente.post("/services", json=FREIO).status_code == 401
    assert cliente.put("/services/1", json={"title": "x"}).status_code == 401
    assert cliente.delete("/services/1").status_code == 401


def test_rotas_de_admin_como_cliente_dao_403(cliente):
    cadastrar(cliente)
    assert entrar(cliente).status_code == 200
    assert cliente.get("/services/all").status_code == 403
    assert cliente.post("/services", json=FREIO).status_code == 403
    assert cliente.put("/services/1", json={"title": "x"}).status_code == 403
    assert cliente.delete("/services/1").status_code == 403


def test_all_nao_e_lido_como_id(admin):
    # Garante a ordem das rotas: "/all" não pode virar 422 por "all" não ser número.
    assert admin.get("/services/all").status_code == 200


def test_seed_carrega_6_e_nao_duplica(cliente):
    from app.db.database import SessionLocal
    from scripts.carregar_servicos import carregar

    with SessionLocal() as sessao:
        assert carregar(sessao) == 6
        assert carregar(sessao) == 0
    assert len(cliente.get("/services").json()) == 6

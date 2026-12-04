"""Testes da pesquisa pública de produtos e serviços."""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("bcrypt")
pytest.importorskip("httpx")

from tests.ajudantes import entrar_como_admin  # noqa: E402


@pytest.fixture
def admin(cliente):
    entrar_como_admin(cliente)
    return cliente


def test_busca_publica_em_produtos_e_servicos(admin):
    admin.post(
        "/products",
        json={
            "name": "Filtro de óleo",
            "brand": "Wega",
            "category": "Filtros",
            "description": "Para motor",
        },
    )
    admin.post(
        "/services",
        json={
            "title": "Troca de óleo",
            "description": "Óleo e filtro",
            "details": "Manutenção preventiva",
            "icon": "droplets",
        },
    )

    resposta = admin.get("/search", params={"q": "óleo"})

    assert resposta.status_code == 200
    dados = resposta.json()
    assert [produto["name"] for produto in dados["products"]] == ["Filtro de óleo"]
    assert [servico["title"] for servico in dados["services"]] == ["Troca de óleo"]
    assert "active" not in dados["products"][0]
    assert "active" not in dados["services"][0]


def test_busca_publica_nao_expoe_itens_escondidos(admin):
    produto = admin.post(
        "/products",
        json={"name": "Produto secreto", "category": "Teste"},
    ).json()
    servico = admin.post(
        "/services",
        json={"title": "Serviço secreto"},
    ).json()
    admin.delete(f"/products/{produto['id']}")
    admin.delete(f"/services/{servico['id']}")

    resposta = admin.get("/search", params={"q": "secreto"})

    assert resposta.status_code == 200
    assert resposta.json() == {"products": [], "services": []}


def test_busca_e_publica_e_exige_termo_com_pelo_menos_dois_caracteres(cliente):
    assert cliente.get("/search", params={"q": "óleo"}).status_code == 200
    assert cliente.get("/search", params={"q": "x"}).status_code == 422


def test_busca_com_espacos_em_branco_devolve_listas_vazias(cliente):
    resposta = cliente.get("/search", params={"q": "   "})

    assert resposta.status_code == 200
    assert resposta.json() == {"products": [], "services": []}

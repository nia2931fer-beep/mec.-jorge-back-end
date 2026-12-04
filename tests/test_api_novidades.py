"""Testes da API de novidades (banco em memória, fotos em pasta temporária).

Se alguma biblioteca da API não estiver instalada, o arquivo inteiro é pulado.
"""

from datetime import datetime, timedelta, timezone

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("bcrypt")
pytest.importorskip("httpx")
pytest.importorskip("multipart")

from tests.ajudantes import EMAIL, SENHA, cadastrar, entrar, entrar_como_admin  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40
PDF = b"%PDF-1.7 " + b"0" * 40
LANCAMENTO = {"title": "Chegou o óleo novo", "summary": "Linha sintética.", "body": "Texto completo.", "kind": "lancamento"}
CAMPOS_DO_CLIENTE = {"id", "title", "summary", "body", "kind", "image", "publishedAt"}


def agora():
    return datetime.now(timezone.utc)


def data(dias):
    """Data ISO daqui a `dias` dias (negativo = passado)."""
    return (agora() + timedelta(days=dias)).isoformat()


def criar(cliente, **mudancas):
    """Cadastra uma novidade (o cliente HTTP precisa estar logado como admin)."""
    resposta = cliente.post("/news", json={**LANCAMENTO, **mudancas})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def trocar_para_cliente_comum(cliente):
    """Sai do admin e entra como cliente comum (o cookie de sessão é trocado)."""
    assert cliente.post("/auth/logout").status_code in (200, 204)
    cadastrar(cliente)
    assert entrar(cliente, EMAIL, SENHA).status_code == 200


@pytest.fixture
def admin(cliente):
    entrar_como_admin(cliente)
    cliente.headers["Origin"] = "http://localhost:5173"
    return cliente


# ------------------------------ acesso ------------------------------
def test_sem_login_a_leitura_da_401(cliente):
    assert cliente.get("/news").status_code == 401
    assert cliente.get("/news/1").status_code == 401


def test_sem_login_as_rotas_de_admin_dao_401(cliente):
    assert cliente.get("/news/all").status_code == 401
    assert cliente.post("/news", json=LANCAMENTO).status_code == 401
    assert cliente.put("/news/1", json={"title": "x"}).status_code == 401
    assert cliente.delete("/news/1").status_code == 401
    assert cliente.post("/news/1/image", files={"file": ("a.png", PNG, "image/png")}).status_code == 401


def test_cliente_comum_le_mas_nao_escreve(admin):
    nova = criar(admin)
    trocar_para_cliente_comum(admin)
    assert admin.get("/news").status_code == 200
    assert admin.get(f"/news/{nova['id']}").status_code == 200
    assert admin.get("/news/all").status_code == 403
    assert admin.post("/news", json=LANCAMENTO).status_code == 403
    assert admin.put(f"/news/{nova['id']}", json={"title": "x"}).status_code == 403
    assert admin.delete(f"/news/{nova['id']}").status_code == 403
    assert admin.post(f"/news/{nova['id']}/image", files={"file": ("a.png", PNG, "image/png")}).status_code == 403


# ------------------------------ leitura ------------------------------
def test_lista_do_cliente_traz_so_os_campos_esperados(admin):
    criar(admin)
    corpo = admin.get("/news").json()
    assert isinstance(corpo, list) and set(corpo[0]) == CAMPOS_DO_CLIENTE


def test_lista_vem_da_mais_nova_para_a_mais_antiga(admin):
    criar(admin, title="Antiga", publishedAt=data(-3))
    criar(admin, title="Recente", publishedAt=data(-1))
    criar(admin, title="Do meio", publishedAt=data(-2))
    titulos = [n["title"] for n in admin.get("/news").json()]
    assert titulos == ["Recente", "Do meio", "Antiga"]


def test_filtro_por_tipo(admin):
    criar(admin, title="A", kind="lancamento")
    criar(admin, title="B", kind="aviso")
    assert [n["title"] for n in admin.get("/news", params={"kind": "aviso"}).json()] == ["B"]


def test_paginacao_pede_pagina_valida(admin):
    assert admin.get("/news", params={"pagina": 0}).status_code == 422
    assert admin.get("/news", params={"pagina": 2}).json() == []


def test_detalhe_inexistente_e_404(admin):
    resposta = admin.get("/news/999")
    assert resposta.status_code == 404 and resposta.json()["detail"] == "Novidade não encontrada."


# ------------------------------ agendamento ------------------------------
def test_novidade_agendada_nao_aparece_para_o_cliente_mas_aparece_no_painel(admin):
    futura = criar(admin, title="Em breve", publishedAt=data(1))
    criar(admin, title="Já saiu", publishedAt=data(-1))
    assert [n["title"] for n in admin.get("/news").json()] == ["Já saiu"]
    assert admin.get(f"/news/{futura['id']}").status_code == 404
    assert {n["title"] for n in admin.get("/news/all").json()} == {"Em breve", "Já saiu"}


def test_sem_data_publica_na_hora(admin):
    assert len(admin.get("/news").json()) == 0
    criar(admin)
    assert len(admin.get("/news").json()) == 1


# ------------------------------ cadastro e edição ------------------------------
def test_cadastro_devolve_201_com_active_true(admin):
    assert criar(admin)["active"] is True


def test_cadastro_so_com_titulo_usa_padroes(admin):
    corpo = admin.post("/news", json={"title": "Aviso"}).json()
    assert corpo["kind"] == "novidade" and corpo["summary"] == "" and corpo["image"] == ""


@pytest.mark.parametrize("corpo, trecho", [
    ({"title": "   "}, "título"),
    ({"title": "x" * 121}, "título"),
    ({"title": "Ok", "kind": "fofoca"}, "tipo"),
    ({"title": "Ok", "summary": "x" * 301}, "resumo"),
    ({"title": "Ok", "body": "x" * 5001}, "texto"),
])
def test_cadastro_invalido_e_422_em_portugues(admin, corpo, trecho):
    resposta = admin.post("/news", json=corpo)
    assert resposta.status_code == 422
    assert trecho in resposta.json()["detail"].lower()


def test_edicao_parcial_mantem_o_resto(admin):
    nova = criar(admin)
    corpo = admin.put(f"/news/{nova['id']}", json={"title": "Novo título"}).json()
    assert corpo["title"] == "Novo título" and corpo["body"] == LANCAMENTO["body"]


def test_edicao_pode_reagendar(admin):
    nova = criar(admin)
    admin.put(f"/news/{nova['id']}", json={"publishedAt": data(2)})
    assert admin.get("/news").json() == []  # saiu do ar até a nova data


def test_edicao_de_id_inexistente_e_404(admin):
    assert admin.put("/news/999", json={"title": "x"}).status_code == 404


# ------------------------------ esconder e reativar ------------------------------
def test_delete_esconde_e_put_reativa(admin):
    nova = criar(admin)
    assert admin.delete(f"/news/{nova['id']}").status_code == 204
    assert admin.get("/news").json() == []
    assert admin.get(f"/news/{nova['id']}").status_code == 404
    assert admin.get("/news/all").json()[0]["active"] is False  # o painel ainda enxerga
    assert admin.put(f"/news/{nova['id']}", json={"active": True}).json()["active"] is True
    assert len(admin.get("/news").json()) == 1


def test_delete_de_id_inexistente_e_404(admin):
    assert admin.delete("/news/999").status_code == 404


def test_all_nao_e_lido_como_id(admin):
    assert admin.get("/news/all").status_code == 200


# ------------------------------ foto ------------------------------
def test_foto_valida_vira_url_completa_em_news(admin):
    nova = criar(admin)
    resposta = admin.post(f"/news/{nova['id']}/image", files={"file": ("a.png", PNG, "image/png")})
    assert resposta.status_code == 200
    assert resposta.json()["image"].startswith("http://testserver/uploads/news/")


def test_foto_da_novidade_recusa_origem_nao_autorizada(admin):
    nova = criar(admin)
    resposta = admin.post(
        f"/news/{nova['id']}/image",
        files={"file": ("a.png", PNG, "image/png")},
        headers={"Origin": "https://site-malicioso.example"},
    )
    assert resposta.status_code == 403
    assert admin.get(f"/news/{nova['id']}").json()["image"] == ""


def test_foto_falsa_ou_de_tipo_errado_da_400(admin):
    nova = criar(admin)
    assert admin.post(f"/news/{nova['id']}/image", files={"file": ("a.png", PDF, "image/png")}).status_code == 400
    assert admin.post(f"/news/{nova['id']}/image", files={"file": ("a.pdf", PDF, "application/pdf")}).status_code == 400


def test_trocar_a_foto_apaga_a_antiga(admin):
    from app.core.config import obter_configuracao

    nova = criar(admin)
    antiga = admin.post(
        f"/news/{nova['id']}/image", files={"file": ("a.png", PNG, "image/png")}
    ).json()["image"]
    pasta = obter_configuracao().pasta_de_uploads / "news"
    nova_imagem = admin.post(
        f"/news/{nova['id']}/image", files={"file": ("b.png", PNG, "image/png")}
    ).json()["image"]

    assert antiga != nova_imagem
    assert not (pasta / antiga.rsplit("/", 1)[-1]).exists()
    assert (pasta / nova_imagem.rsplit("/", 1)[-1]).exists()

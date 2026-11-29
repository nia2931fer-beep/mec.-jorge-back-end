"""Testes da API de mensagens de contato, de ponta a ponta (banco em memória).

Se alguma biblioteca da API não estiver instalada, o arquivo inteiro é pulado.
"""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("bcrypt")
pytest.importorskip("httpx")

from tests.ajudantes import cadastrar, entrar, entrar_como_admin  # noqa: E402

VALIDA = {"nome": "Carlos Lima", "telefone": "(35) 99804-8483", "texto": "Preciso de um orçamento."}


def enviar(cliente, **mudancas):
    return cliente.post("/mensagens", json={**VALIDA, **mudancas})


# ------------------------------ envio (público) ---------------------
def test_envio_publico_da_201_e_nao_devolve_dados_internos(cliente):
    resposta = enviar(cliente)
    assert resposta.status_code == 201
    assert resposta.json() == {"mensagem": "Recebemos sua mensagem. Em breve entraremos em contato."}


def test_telefone_e_guardado_so_com_digitos(cliente):
    enviar(cliente)
    entrar_como_admin(cliente)
    item = cliente.get("/mensagens").json()["itens"][0]
    assert item["telefone"] == "35998048483"
    assert item["lida"] is False


def test_telefone_com_mais55_e_normalizado(cliente):
    enviar(cliente, telefone="+55 35 99804-8483")
    entrar_como_admin(cliente)
    assert cliente.get("/mensagens").json()["itens"][0]["telefone"] == "35998048483"


def test_telefone_sem_ddd_da_422(cliente):
    resposta = enviar(cliente, telefone="99804-8483")
    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "Informe um telefone com DDD."


def test_nome_so_com_espacos_da_422(cliente):
    resposta = enviar(cliente, nome="     ")
    assert resposta.status_code == 422


def test_texto_longo_demais_da_422_em_portugues(cliente):
    resposta = enviar(cliente, texto="a" * 2001)
    assert resposta.status_code == 422
    assert "no máximo 2000" in resposta.json()["detail"]


def test_campo_escondido_preenchido_descarta_sem_avisar_o_robo(cliente):
    resposta = enviar(cliente, website="http://spam.example")
    assert resposta.status_code == 201  # o robô acha que deu certo
    entrar_como_admin(cliente)
    assert cliente.get("/mensagens").json()["total"] == 0


def test_sexto_envio_seguido_da_429(cliente):
    for _ in range(5):
        assert enviar(cliente).status_code == 201
    resposta = enviar(cliente)
    assert resposta.status_code == 429
    assert "muitas mensagens" in resposta.json()["detail"]


# ---------------------------- painel (admin) ------------------------
def test_listagem_exige_login_e_admin(cliente):
    assert cliente.get("/mensagens").status_code == 401
    assert cliente.get("/mensagens/nao-lidas").status_code == 401
    cadastrar(cliente)
    entrar(cliente)
    assert cliente.get("/mensagens").status_code == 403
    assert cliente.patch("/mensagens/1/lida").status_code == 403
    assert cliente.delete("/mensagens/1").status_code == 403


def test_listagem_vem_da_mais_nova_para_a_mais_antiga_e_filtra_por_lida(cliente):
    enviar(cliente, nome="Primeiro")
    enviar(cliente, nome="Segundo")
    entrar_como_admin(cliente)
    pagina = cliente.get("/mensagens", headers={}).json()
    assert [m["nome"] for m in pagina["itens"]] == ["Segundo", "Primeiro"]
    cliente.patch(f"/mensagens/{pagina['itens'][0]['id']}/lida")
    assert cliente.get("/mensagens?lida=true").json()["total"] == 1
    assert cliente.get("/mensagens?lida=false").json()["itens"][0]["nome"] == "Primeiro"


def test_resposta_do_painel_nao_vai_para_o_cache(cliente):
    entrar_como_admin(cliente)
    assert cliente.get("/mensagens").headers["cache-control"] == "no-store"


def test_contador_de_nao_lidas(cliente):
    enviar(cliente)
    enviar(cliente)
    entrar_como_admin(cliente)
    assert cliente.get("/mensagens/nao-lidas").json() == {"total": 2}
    cliente.patch("/mensagens/1/lida")
    assert cliente.get("/mensagens/nao-lidas").json() == {"total": 1}


def test_marcar_como_lida_devolve_a_mensagem(cliente):
    enviar(cliente)
    entrar_como_admin(cliente)
    resposta = cliente.patch("/mensagens/1/lida")
    assert resposta.status_code == 200
    assert resposta.json()["lida"] is True


def test_marcar_como_lida_de_id_inexistente_da_404(cliente):
    entrar_como_admin(cliente)
    resposta = cliente.patch("/mensagens/999/lida")
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Mensagem não encontrada."


def test_apagar_da_204_e_depois_404(cliente):
    enviar(cliente)
    entrar_como_admin(cliente)
    assert cliente.delete("/mensagens/1").status_code == 204
    assert cliente.delete("/mensagens/1").status_code == 404
    assert cliente.get("/mensagens").json()["total"] == 0


def test_paginacao_e_limite_de_por_pagina(cliente):
    for i in range(3):
        enviar(cliente, nome=f"Pessoa {i}")
    entrar_como_admin(cliente)
    pagina = cliente.get("/mensagens?pagina=2&por_pagina=2").json()
    assert pagina["total"] == 3 and len(pagina["itens"]) == 1
    assert cliente.get("/mensagens?por_pagina=101").status_code == 422
    assert cliente.get("/mensagens?pagina=0").status_code == 422


# -------------------------------- CORS ------------------------------
@pytest.mark.parametrize("metodo", ["PATCH", "DELETE"])
def test_cors_libera_patch_e_delete_para_o_site(cliente, metodo):
    resposta = cliente.options(
        "/mensagens/1",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": metodo,
        },
    )
    assert resposta.status_code == 200
    assert metodo in resposta.headers["access-control-allow-methods"]

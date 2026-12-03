"""Testes de "Minha conta": editar nome, e-mail e senha (administrador e cliente)."""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("bcrypt")
pytest.importorskip("httpx")

from tests.ajudantes import (  # noqa: E402
    EMAIL,
    EMAIL_ADMIN,
    SENHA,
    SENHA_ADMIN,
    cadastrar,
    entrar,
    entrar_como_admin,
)

NOVA = "novasenha456"


@pytest.fixture
def ana(cliente):
    """Cliente comum logado."""
    cadastrar(cliente)
    assert entrar(cliente).status_code == 200
    return cliente


@pytest.fixture
def admin(cliente):
    entrar_como_admin(cliente)
    return cliente


# ------------------------------ acesso ------------------------------
def test_sem_login_as_duas_rotas_dao_401(cliente):
    assert cliente.put("/usuarios/me", json={"nome": "X"}).status_code == 401
    assert cliente.put("/usuarios/me/senha", json={"senhaAtual": SENHA, "senhaNova": NOVA}).status_code == 401


# ------------------------------ nome ------------------------------
def test_cliente_troca_o_nome_sem_pedir_senha(ana):
    resposta = ana.put("/usuarios/me", json={"nome": "  Ana Maria  "})
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Ana Maria"
    assert ana.get("/auth/me").json()["nome"] == "Ana Maria"  # ficou gravado


def test_admin_tambem_troca_o_nome_e_continua_admin(admin):
    resposta = admin.put("/usuarios/me", json={"nome": "Jorge"})
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Jorge" and resposta.json()["papel"] == "admin"


def test_nome_vazio_ou_so_de_espacos_e_422(ana):
    assert ana.put("/usuarios/me", json={"nome": "   "}).status_code == 422


def test_corpo_vazio_nao_muda_nada(ana):
    resposta = ana.put("/usuarios/me", json={})
    assert resposta.status_code == 200 and resposta.json()["email"] == EMAIL


def test_enviar_papel_admin_e_ignorado(ana):
    """Ninguém vira administrador editando a própria conta."""
    resposta = ana.put("/usuarios/me", json={"nome": "Ana", "papel": "admin"})
    assert resposta.status_code == 200 and resposta.json()["papel"] == "client"
    assert ana.get("/admin/status").status_code == 403  # segue sem acesso de admin


def test_resposta_nunca_traz_senha(ana):
    corpo = ana.put("/usuarios/me", json={"nome": "Ana"}).json()
    assert "senha" not in corpo and "senhaHash" not in corpo and "senha_hash" not in corpo


# ------------------------------ e-mail ------------------------------
def test_trocar_email_exige_a_senha_atual(ana):
    resposta = ana.put("/usuarios/me", json={"email": "novo@exemplo.com"})
    assert resposta.status_code == 422 and resposta.json()["detail"] == "A senha atual está incorreta."
    errada = ana.put("/usuarios/me", json={"email": "novo@exemplo.com", "senhaAtual": "errada123"})
    assert errada.status_code == 422


def test_trocar_email_com_a_senha_certa_e_login_com_o_novo(ana):
    resposta = ana.put("/usuarios/me", json={"email": "  NOVO@Exemplo.com ", "senhaAtual": SENHA})
    assert resposta.status_code == 200 and resposta.json()["email"] == "novo@exemplo.com"
    ana.post("/auth/logout")
    assert entrar(ana, "novo@exemplo.com", SENHA).status_code == 200
    ana.post("/auth/logout")
    assert entrar(ana, EMAIL, SENHA).status_code == 401  # o antigo deixou de valer


def test_email_de_outra_conta_da_409(ana):
    cadastrar(ana, email="outra@exemplo.com", nome="Outra")  # cria a outra conta (não troca a sessão)
    resposta = ana.put("/usuarios/me", json={"email": "outra@exemplo.com", "senhaAtual": SENHA})
    assert resposta.status_code == 409 and resposta.json()["detail"] == "Já existe uma conta com este e-mail."


def test_reenviar_o_proprio_email_nao_da_409_nem_pede_senha(ana):
    resposta = ana.put("/usuarios/me", json={"email": EMAIL.upper()})
    assert resposta.status_code == 200 and resposta.json()["email"] == EMAIL


def test_email_invalido_e_422(ana):
    assert ana.put("/usuarios/me", json={"email": "isto-nao-e-email", "senhaAtual": SENHA}).status_code == 422


def test_admin_troca_o_proprio_email(admin):
    resposta = admin.put("/usuarios/me", json={"email": "jorge@exemplo.com", "senhaAtual": SENHA_ADMIN})
    assert resposta.status_code == 200 and resposta.json()["papel"] == "admin"
    admin.post("/auth/logout")
    assert entrar(admin, "jorge@exemplo.com", SENHA_ADMIN).status_code == 200


# ------------------------------ senha ------------------------------
def test_trocar_senha_da_204_e_so_a_nova_entra(ana):
    resposta = ana.put("/usuarios/me/senha", json={"senhaAtual": SENHA, "senhaNova": NOVA})
    assert resposta.status_code == 204
    ana.post("/auth/logout")
    assert entrar(ana, EMAIL, SENHA).status_code == 401
    assert entrar(ana, EMAIL, NOVA).status_code == 200


def test_admin_troca_a_propria_senha(admin):
    assert admin.put("/usuarios/me/senha", json={"senhaAtual": SENHA_ADMIN, "senhaNova": NOVA}).status_code == 204
    admin.post("/auth/logout")
    assert entrar(admin, EMAIL_ADMIN, NOVA).status_code == 200


def test_senha_atual_errada_da_422_e_nada_muda(ana):
    resposta = ana.put("/usuarios/me/senha", json={"senhaAtual": "errada123", "senhaNova": NOVA})
    assert resposta.status_code == 422 and resposta.json()["detail"] == "A senha atual está incorreta."
    ana.post("/auth/logout")
    assert entrar(ana, EMAIL, SENHA).status_code == 200  # a antiga continua valendo


def test_nova_senha_igual_a_atual_e_recusada(ana):
    resposta = ana.put("/usuarios/me/senha", json={"senhaAtual": SENHA, "senhaNova": SENHA})
    assert resposta.status_code == 422 and "diferente" in resposta.json()["detail"]


@pytest.mark.parametrize("corpo", [
    {"senhaAtual": SENHA, "senhaNova": "123"},            # curta demais
    {"senhaAtual": SENHA, "senhaNova": "a" * 80},         # passa dos 72 bytes do bcrypt
    {"senhaNova": NOVA},                                   # faltou a atual
])
def test_senha_nova_invalida_ou_faltando_campo_e_422(ana, corpo):
    assert ana.put("/usuarios/me/senha", json=corpo).status_code == 422


def test_erros_demais_da_senha_atual_bloqueiam_com_429(ana):
    for _ in range(5):
        assert ana.put("/usuarios/me/senha", json={"senhaAtual": "errada123", "senhaNova": NOVA}).status_code == 422
    # Mesmo acertando agora, o bloqueio vale até a janela passar
    assert ana.put("/usuarios/me/senha", json={"senhaAtual": SENHA, "senhaNova": NOVA}).status_code == 429

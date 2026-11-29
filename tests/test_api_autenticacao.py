"""Testes da API de login, de ponta a ponta (rota -> serviço -> banco em memória).

Usam um hasher falso (rápido) e um limitador novo a cada teste. Se alguma biblioteca
da API não estiver instalada, o arquivo inteiro é pulado em vez de dar erro.
"""

import pytest
import jwt

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("bcrypt")
pytest.importorskip("httpx")

from app.core.tokens import TokenJWT  # noqa: E402
from tests.ajudantes import (  # noqa: E402
    EMAIL,
    SENHA,
    cadastrar,
    criar_admin,
    entrar,
)
from tests.conftest import CHAVE_DE_TESTE  # noqa: E402

MSG_CREDENCIAIS = "E-mail ou senha incorretos."


# ----------------------------- cadastro -----------------------------
def test_cadastro_devolve_papel_cliente_e_nunca_a_senha(cliente):
    usuario = cadastrar(cliente)
    assert usuario["papel"] == "client"
    assert "senha" not in usuario and "senhaHash" not in usuario and "senha_hash" not in usuario


def test_cadastro_cria_sessao_valida_por_120_minutos(cliente):
    resposta = cliente.post(
        "/usuarios",
        json={"nome": "Novo Usuario", "email": "novo@exemplo.com", "senha": SENHA},
    )

    assert resposta.status_code == 201
    cookie = resposta.headers["set-cookie"]
    assert "sessao=" in cookie
    assert "httponly" in cookie.lower()
    assert "max-age=7200" in cookie.lower()

    token = cliente.cookies.get("sessao")
    dados = jwt.decode(token, CHAVE_DE_TESTE, algorithms=["HS256"])
    assert dados["exp"] - dados["iat"] == 120 * 60

    resposta_me = cliente.get("/auth/me")
    assert resposta_me.status_code == 200
    assert resposta_me.json()["email"] == "novo@exemplo.com"


def test_cadastro_ignora_papel_enviado_no_corpo(cliente):
    """Ninguém vira admin pedindo pela internet."""
    resposta = cliente.post(
        "/usuarios",
        json={"nome": "Mallory", "email": "m@exemplo.com", "senha": SENHA, "papel": "admin"},
    )
    assert resposta.status_code == 201
    assert resposta.json()["papel"] == "client"


# ------------------------------ login -------------------------------
def test_login_correto_grava_cookie_seguro_e_devolve_usuario(cliente):
    cadastrar(cliente)
    resposta = entrar(cliente)
    assert resposta.status_code == 200
    assert resposta.json()["email"] == EMAIL
    cookie = resposta.headers["set-cookie"].lower()
    assert cookie.startswith("sessao=")
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert resposta.headers["cache-control"] == "no-store"


def test_login_cookie_tambem_expira_em_120_minutos(cliente):
    cadastrar(cliente)
    resposta = entrar(cliente)

    assert resposta.status_code == 200
    assert "max-age=7200" in resposta.headers["set-cookie"].lower()

    token = cliente.cookies.get("sessao")
    dados = jwt.decode(token, CHAVE_DE_TESTE, algorithms=["HS256"])
    assert dados["exp"] - dados["iat"] == 120 * 60


def test_login_normaliza_o_email(cliente):
    cadastrar(cliente)
    assert entrar(cliente, email="  ANA@Exemplo.com ").status_code == 200


def test_senha_errada_e_email_inexistente_dao_a_mesma_resposta(cliente):
    cadastrar(cliente)
    errada = entrar(cliente, senha="outra-senha")
    inexistente = entrar(cliente, email="ninguem@exemplo.com")
    assert errada.status_code == inexistente.status_code == 401
    assert errada.json()["detail"] == inexistente.json()["detail"] == MSG_CREDENCIAIS
    assert "set-cookie" not in errada.headers


def test_login_sem_senha_da_422_em_portugues(cliente):
    resposta = cliente.post("/auth/login", json={"email": EMAIL})
    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "O campo 'senha' é obrigatório."


# --------------------------- sessão (me/logout) ---------------------
def test_me_sem_login_da_401(cliente):
    resposta = cliente.get("/auth/me")
    assert resposta.status_code == 401
    assert resposta.json()["detail"] == "Você precisa entrar na sua conta."


def test_me_depois_do_login_devolve_o_usuario(cliente):
    cadastrar(cliente)
    entrar(cliente)
    resposta = cliente.get("/auth/me")
    assert resposta.status_code == 200
    assert resposta.json()["email"] == EMAIL
    assert resposta.json()["papel"] == "client"


def test_logout_encerra_a_sessao(cliente):
    cadastrar(cliente)
    entrar(cliente)
    assert cliente.post("/auth/logout").status_code == 204
    assert cliente.get("/auth/me").status_code == 401


def test_logout_sem_estar_logado_nao_da_erro(cliente):
    assert cliente.post("/auth/logout").status_code == 204


def test_token_adulterado_ou_lixo_da_401(cliente):
    for lixo in ["abc.def.ghi", "qualquer-coisa", "x" * 300]:
        resposta = cliente.get("/auth/me", headers={"Cookie": f"sessao={lixo}"})
        assert resposta.status_code == 401


def test_token_vencido_da_401(cliente):
    usuario = cadastrar(cliente)
    vencido = TokenJWT(CHAVE_DE_TESTE, horas=-1).emitir(usuario["id"])
    resposta = cliente.get("/auth/me", headers={"Cookie": f"sessao={vencido}"})
    assert resposta.status_code == 401
    assert resposta.json()["detail"] == "Sua sessão expirou ou é inválida. Entre novamente."


def test_token_assinado_com_outra_chave_da_401(cliente):
    usuario = cadastrar(cliente)
    falso = TokenJWT("a" * 50, horas=8).emitir(usuario["id"])
    resposta = cliente.get("/auth/me", headers={"Cookie": f"sessao={falso}"})
    assert resposta.status_code == 401


def test_token_de_usuario_que_nao_existe_mais_da_401(cliente):
    token = TokenJWT(CHAVE_DE_TESTE, horas=8).emitir(9999)
    resposta = cliente.get("/auth/me", headers={"Cookie": f"sessao={token}"})
    assert resposta.status_code == 401


# ------------------------------ admin -------------------------------
def test_admin_sem_login_da_401(cliente):
    assert cliente.get("/admin/status").status_code == 401


def test_admin_com_cliente_da_403(cliente):
    cadastrar(cliente)
    entrar(cliente)
    resposta = cliente.get("/admin/status")
    assert resposta.status_code == 403
    assert resposta.json()["detail"] == "Sua conta não tem permissão para acessar esta página."


def test_admin_com_admin_da_200(cliente):
    criar_admin()
    assert entrar(cliente, email="admin@exemplo.com", senha="admin1234").status_code == 200
    resposta = cliente.get("/admin/status")
    assert resposta.status_code == 200
    assert resposta.json()["usuario"] == "Admin"


# ------------------------ limite de tentativas ----------------------
def test_bloqueia_depois_de_5_senhas_erradas(cliente):
    cadastrar(cliente)
    for _ in range(5):
        assert entrar(cliente, senha="errada").status_code == 401
    assert entrar(cliente, senha="errada").status_code == 429
    # Bloqueado é bloqueado: nem a senha CERTA passa durante a janela.
    assert entrar(cliente).status_code == 429


def test_login_certo_zera_o_contador(cliente):
    cadastrar(cliente)
    for _ in range(4):
        assert entrar(cliente, senha="errada").status_code == 401
    assert entrar(cliente).status_code == 200
    for _ in range(4):
        assert entrar(cliente, senha="errada").status_code == 401
    assert entrar(cliente).status_code == 200


def test_429_tem_mensagem_em_portugues(cliente):
    for _ in range(5):
        entrar(cliente, email="ninguem@exemplo.com")
    resposta = entrar(cliente, email="ninguem@exemplo.com")
    assert resposta.status_code == 429
    assert "Muitas tentativas" in resposta.json()["detail"]


# -------------------------------- CORS ------------------------------
def test_cors_libera_so_o_site_configurado(cliente):
    pedido = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
    permitido = cliente.options("/auth/login", headers={"Origin": "http://localhost:5173", **pedido})
    assert permitido.status_code == 200
    assert permitido.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert permitido.headers["access-control-allow-credentials"] == "true"

    estranho = cliente.options("/auth/login", headers={"Origin": "http://site-malicioso.com", **pedido})
    assert "access-control-allow-origin" not in estranho.headers

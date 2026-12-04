"""Testes do fluxo público de solicitação e redefinição de senha."""

import hashlib
import re
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("bcrypt")
pytest.importorskip("httpx")

from app.api.dependencies import obter_enviador_de_email_recuperacao  # noqa: E402
from app.core.datas import agora_utc  # noqa: E402
from app.core.exceptions import EmailNaoEnviado  # noqa: E402
from app.db.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import TokenRedefinicaoSenha  # noqa: E402
from tests.ajudantes import EMAIL, SENHA, cadastrar, entrar  # noqa: E402

MENSAGEM_PEDIDO = (
    "Se houver uma conta com esse e-mail, enviaremos instruções para redefinir a senha."
)


class EmailCapturado:
    def __init__(self):
        self.enviados = []

    def enviar(self, para, assunto, texto):
        self.enviados.append((para, assunto, texto))


@pytest.fixture
def email_capturado(cliente):
    enviador = EmailCapturado()
    app.dependency_overrides[obter_enviador_de_email_recuperacao] = lambda: enviador
    return enviador


def _token_do_email(enviador):
    corpo = enviador.enviados[-1][2]
    link = re.search(r"https?://\S+", corpo).group(0)
    return parse_qs(urlparse(link).fragment)["token"][0]


def test_pedido_nao_revela_se_o_email_existe(cliente, email_capturado):
    cadastrar(cliente)
    existente = cliente.post("/auth/forgot-password", json={"email": EMAIL})
    inexistente = cliente.post(
        "/auth/forgot-password", json={"email": "ninguem@exemplo.com"}
    )

    assert existente.status_code == inexistente.status_code == 202
    assert existente.json() == inexistente.json() == {"mensagem": MENSAGEM_PEDIDO}
    assert len(email_capturado.enviados) == 1
    assert email_capturado.enviados[0][0] == EMAIL


def test_token_e_armazenado_com_hash_e_so_pode_ser_usado_uma_vez(
    cliente, email_capturado
):
    cadastrar(cliente)
    assert cliente.post("/auth/forgot-password", json={"email": EMAIL}).status_code == 202
    token = _token_do_email(email_capturado)

    with SessionLocal() as sessao:
        registro = sessao.query(TokenRedefinicaoSenha).one()
        assert registro.hash_token == hashlib.sha256(token.encode()).hexdigest()
        assert registro.hash_token != token

    redefinicao = cliente.post(
        "/auth/reset-password",
        json={"token": token, "senhaNova": "senha-nova-123"},
    )
    repetida = cliente.post(
        "/auth/reset-password",
        json={"token": token, "senhaNova": "senha-outra-123"},
    )

    assert redefinicao.status_code == 204
    assert repetida.status_code == 400
    assert entrar(cliente, senha="senha-nova-123").status_code == 200
    assert entrar(cliente, senha=SENHA).status_code == 401


def test_token_invalido_e_senha_curta_sao_recusados(cliente, email_capturado):
    invalido = cliente.post(
        "/auth/reset-password",
        json={"token": "t" * 32, "senhaNova": "senha-nova-123"},
    )
    curta = cliente.post(
        "/auth/reset-password",
        json={"token": "t" * 32, "senhaNova": "123"},
    )

    assert invalido.status_code == 400
    assert invalido.json()["detail"] == "O link de redefinição é inválido ou expirou."
    assert curta.status_code == 422


def test_link_expirado_nao_redefine_a_senha(cliente, email_capturado):
    cadastrar(cliente)
    cliente.post("/auth/forgot-password", json={"email": EMAIL})
    token = _token_do_email(email_capturado)

    with SessionLocal() as sessao:
        registro = sessao.query(TokenRedefinicaoSenha).one()
        registro.expira_em = agora_utc() - timedelta(minutes=1)
        sessao.commit()

    resposta = cliente.post(
        "/auth/reset-password",
        json={"token": token, "senhaNova": "senha-nova-123"},
    )
    assert resposta.status_code == 400


def test_nova_solicitacao_invalida_o_link_anterior(cliente, email_capturado):
    cadastrar(cliente)
    cliente.post("/auth/forgot-password", json={"email": EMAIL})
    token_antigo = _token_do_email(email_capturado)
    cliente.post("/auth/forgot-password", json={"email": EMAIL})
    token_novo = _token_do_email(email_capturado)

    assert token_antigo != token_novo
    assert cliente.post(
        "/auth/reset-password",
        json={"token": token_antigo, "senhaNova": "senha-nova-123"},
    ).status_code == 400
    assert cliente.post(
        "/auth/reset-password",
        json={"token": token_novo, "senhaNova": "senha-nova-123"},
    ).status_code == 204


def test_falha_do_provedor_nao_revela_se_o_email_existe(cliente, caplog):
    class EmailComFalha:
        def enviar(self, *_args):
            raise EmailNaoEnviado()

    app.dependency_overrides[obter_enviador_de_email_recuperacao] = lambda: EmailComFalha()
    cadastrar(cliente)

    resposta = cliente.post("/auth/forgot-password", json={"email": EMAIL})

    assert resposta.status_code == 202
    assert resposta.json() == {"mensagem": MENSAGEM_PEDIDO}
    assert "Falha ao enviar e-mail de redefinição" in caplog.text


def test_pedidos_de_redefinicao_sao_limitados_por_email(cliente, email_capturado):
    for _ in range(5):
        assert cliente.post(
            "/auth/forgot-password", json={"email": "ninguem@exemplo.com"}
        ).status_code == 202

    resposta = cliente.post(
        "/auth/forgot-password", json={"email": "ninguem@exemplo.com"}
    )
    assert resposta.status_code == 429

"""Testes do envio de e-mail, com um servidor SMTP de mentira (nada sai da máquina)."""

import smtplib

import pytest

from app.core import envio_email
from app.core.config import Configuracao, ConfiguracaoInvalida
from app.core.envio_email import (
    EnviadorNoConsole,
    EnviadorResend,
    EnviadorSMTP,
    criar_enviador,
)
from app.core.exceptions import EmailNaoEnviado


class SMTPDeMentira:
    """Imita o smtplib.SMTP e anota o que foi pedido."""

    chamadas: list = []
    falhar = False

    def __init__(self, host, porta, timeout=None):
        if SMTPDeMentira.falhar:
            raise smtplib.SMTPConnectError(421, "fora do ar")
        self.chamadas = SMTPDeMentira.chamadas = [("conectar", host, porta)]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self, context=None):
        self.chamadas.append(("starttls",))

    def login(self, usuario, senha):
        self.chamadas.append(("login", usuario, senha))

    def send_message(self, mensagem):
        self.chamadas.append(("enviar", mensagem["To"], mensagem["Subject"], mensagem.get_content()))


@pytest.fixture(autouse=True)
def smtp_falso(monkeypatch):
    SMTPDeMentira.falhar = False
    monkeypatch.setattr(envio_email.smtplib, "SMTP", SMTPDeMentira)


def _enviador():
    return EnviadorSMTP("smtp.exemplo.com", 587, "usuario", "senha", "Jorge <j@exemplo.com>")


def test_envia_com_starttls_login_e_corpo():
    _enviador().enviar("ana@exemplo.com", "Assunto", "Olá!")
    nomes = [c[0] for c in SMTPDeMentira.chamadas]
    assert nomes == ["conectar", "starttls", "login", "enviar"]
    assert SMTPDeMentira.chamadas[-1][1:3] == ("ana@exemplo.com", "Assunto")
    assert "Olá!" in SMTPDeMentira.chamadas[-1][3]


def test_falha_do_provedor_vira_email_nao_enviado():
    SMTPDeMentira.falhar = True
    with pytest.raises(EmailNaoEnviado):
        _enviador().enviar("ana@exemplo.com", "Assunto", "Olá!")


def test_quebra_de_linha_no_endereco_nao_vira_injecao_de_cabecalho():
    with pytest.raises(EmailNaoEnviado):
        _enviador().enviar("ana@exemplo.com\nBcc: alguem@x.com", "Assunto", "Olá!")


def test_sem_smtp_host_usa_o_console():
    assert isinstance(criar_enviador(Configuracao()), EnviadorNoConsole)


def test_com_smtp_host_usa_smtp():
    config = Configuracao(smtp_host="smtp.exemplo.com", smtp_usuario="u", email_remetente="j@x.com")
    assert isinstance(criar_enviador(config), EnviadorSMTP)


def test_com_chave_resend_usa_api_https(monkeypatch):
    chamadas = []

    class Resposta:
        def raise_for_status(self):
            return None

    def post(url, **kwargs):
        chamadas.append((url, kwargs))
        return Resposta()

    monkeypatch.setattr(envio_email.httpx, "post", post)
    config = Configuracao(resend_api_key="chave-de-teste", email_remetente="Jorge <j@x.com>")
    enviador = criar_enviador(config)
    assert isinstance(enviador, EnviadorResend)
    enviador.enviar("ana@exemplo.com", "Assunto", "Corpo")
    assert chamadas[0][0] == EnviadorResend.URL_API
    assert chamadas[0][1]["headers"]["Authorization"] == "Bearer chave-de-teste"
    assert chamadas[0][1]["json"] == {
        "from": "Jorge <j@x.com>",
        "to": ["ana@exemplo.com"],
        "subject": "Assunto",
        "text": "Corpo",
    }


def test_falha_http_do_resend_vira_email_nao_enviado(monkeypatch):
    def post(*_args, **_kwargs):
        raise envio_email.httpx.TimeoutException("tempo esgotado")

    monkeypatch.setattr(envio_email.httpx, "post", post)
    with pytest.raises(EmailNaoEnviado):
        EnviadorResend("chave-de-teste", "Jorge <j@x.com>").enviar(
            "ana@exemplo.com", "Assunto", "Corpo"
        )


def test_recuperacao_nao_permite_enviador_de_console():
    with pytest.raises(ConfiguracaoInvalida, match="RESEND_API_KEY ou SMTP_HOST"):
        criar_enviador(Configuracao(), permitir_console=False)


def test_console_mostra_o_email(capsys):
    EnviadorNoConsole().enviar("ana@exemplo.com", "Assunto", "Corpo")
    saida = capsys.readouterr().out
    assert "ana@exemplo.com" in saida and "Assunto" in saida and "Corpo" in saida

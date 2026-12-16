"""Testes do envio de e-mail, com um servidor SMTP de mentira (nada sai da máquina)."""

import smtplib

import pytest

from app.core import envio_email
from app.core.config import Configuracao
from app.core.envio_email import EnviadorNoConsole, EnviadorSMTP, criar_enviador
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


def test_console_mostra_o_email(capsys):
    EnviadorNoConsole().enviar("ana@exemplo.com", "Assunto", "Corpo")
    saida = capsys.readouterr().out
    assert "ana@exemplo.com" in saida and "Assunto" in saida and "Corpo" in saida

"""Envio de e-mail.

Como no hash e no token, o resto do sistema depende do CONTRATO `EnviadorDeEmail`.
Em produção entra o SMTP de verdade; em desenvolvimento, o que só imprime no terminal;
nos testes, um enviador falso.

Usa só a biblioteca padrão do Python (smtplib): nenhuma instalação nova.
"""

from __future__ import annotations

import smtplib
import ssl
from abc import ABC, abstractmethod
from email.message import EmailMessage

import httpx

from app.core.config import Configuracao, ConfiguracaoInvalida
from app.core.exceptions import EmailNaoEnviado


class EnviadorDeEmail(ABC):
    """Contrato de envio de e-mail."""

    @abstractmethod
    def enviar(self, para: str, assunto: str, texto: str) -> None:
        """Envia um e-mail de texto simples.

        Raises:
            EmailNaoEnviado: se o provedor recusou ou não respondeu.
        """


class EnviadorSMTP(EnviadorDeEmail):
    """Envia por um servidor SMTP com STARTTLS (porta 587), o padrão dos provedores."""

    def __init__(self, host: str, porta: int, usuario: str, senha: str, remetente: str) -> None:
        self._host = host
        self._porta = porta
        self._usuario = usuario
        self._senha = senha
        self._remetente = remetente

    def enviar(self, para: str, assunto: str, texto: str) -> None:
        try:
            # Montar a mensagem também fica dentro do try: um cabeçalho com quebra de
            # linha (tentativa de "injeção de cabeçalho") levanta ValueError aqui.
            mensagem = EmailMessage()
            mensagem["From"] = self._remetente
            mensagem["To"] = para
            mensagem["Subject"] = assunto
            mensagem.set_content(texto)
            with smtplib.SMTP(self._host, self._porta, timeout=15) as servidor:
                servidor.starttls(context=ssl.create_default_context())
                if self._usuario:
                    servidor.login(self._usuario, self._senha)
                servidor.send_message(mensagem)
        except (smtplib.SMTPException, OSError, ValueError) as erro:
            # ValueError: cabeçalho inválido (ex.: quebra de linha no endereço).
            raise EmailNaoEnviado() from erro


class EnviadorResend(EnviadorDeEmail):
    """Envia e-mails pela API HTTPS do Resend."""

    URL_API = "https://api.resend.com/emails"

    def __init__(self, chave_api: str, remetente: str) -> None:
        self._chave_api = chave_api
        self._remetente = remetente

    def enviar(self, para: str, assunto: str, texto: str) -> None:
        try:
            resposta = httpx.post(
                self.URL_API,
                headers={"Authorization": f"Bearer {self._chave_api}"},
                json={
                    "from": self._remetente,
                    "to": [para],
                    "subject": assunto,
                    "text": texto,
                },
                timeout=15,
            )
            resposta.raise_for_status()
        except (httpx.HTTPError, ValueError) as erro:
            raise EmailNaoEnviado() from erro


class EnviadorNoConsole(EnviadorDeEmail):
    """Não envia nada: mostra o e-mail no terminal. Serve para testar sem provedor."""

    def enviar(self, para: str, assunto: str, texto: str) -> None:
        print(f"\n--- E-MAIL (simulado) ---\nPara: {para}\nAssunto: {assunto}\n\n{texto}\n-------------------------")


def criar_enviador(
    config: Configuracao, *, permitir_console: bool = True
) -> EnviadorDeEmail:
    """Prefere Resend, depois SMTP; o console é opcional para ambientes locais."""
    if config.resend_api_key:
        return EnviadorResend(config.resend_api_key, config.email_remetente)
    if not config.smtp_host:
        if permitir_console:
            return EnviadorNoConsole()
        raise ConfiguracaoInvalida(
            "Configure RESEND_API_KEY ou SMTP_HOST para enviar e-mails de recuperação."
        )
    return EnviadorSMTP(
        config.smtp_host,
        config.smtp_porta,
        config.smtp_usuario,
        config.smtp_senha,
        config.email_remetente or config.smtp_usuario,
    )

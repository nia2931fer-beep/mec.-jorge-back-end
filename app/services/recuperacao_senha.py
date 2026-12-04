"""Solicitação e confirmação de redefinição de senha."""

from __future__ import annotations

import hashlib
import logging
import secrets
from datetime import timedelta, timezone
from urllib.parse import quote

from app.core.datas import agora_utc
from app.core.envio_email import EnviadorDeEmail
from app.core.exceptions import EmailNaoEnviado, TokenRedefinicaoInvalido
from app.core.limitador import LimitadorDeTentativas
from app.core.security import HashDeSenha
from app.models import TokenRedefinicaoSenha
from app.repositories import TokenRedefinicaoSenhaRepositorio, UsuarioRepositorio

logger = logging.getLogger(__name__)

MAXIMO_SOLICITACOES_POR_EMAIL = 5
MAXIMO_SOLICITACOES_POR_ORIGEM = 20
MAXIMO_TENTATIVAS_DE_CONFIRMACAO = 10


class RecuperacaoSenhaServico:
    """Gera links temporários e troca a senha após validar o token de uso único."""

    def __init__(
        self,
        usuarios: UsuarioRepositorio,
        tokens: TokenRedefinicaoSenhaRepositorio,
        hasher: HashDeSenha,
        enviador: EnviadorDeEmail,
        limitador: LimitadorDeTentativas,
        frontend_url: str,
        expira_em_minutos: int,
    ) -> None:
        self._usuarios = usuarios
        self._tokens = tokens
        self._hasher = hasher
        self._enviador = enviador
        self._limitador = limitador
        self._frontend_url = frontend_url.rstrip("/")
        self._expira_em_minutos = expira_em_minutos

    def solicitar(self, email: str, origem: str) -> tuple[str, str, str] | None:
        """Prepara redefinição sem revelar se o endereço está cadastrado."""
        email_normalizado = email.strip().lower()
        chave_email = f"redefinicao:email:{email_normalizado}"
        chave_origem = f"redefinicao:origem:{origem}"
        self._limitador.verificar(chave_email, MAXIMO_SOLICITACOES_POR_EMAIL)
        self._limitador.verificar(chave_origem, MAXIMO_SOLICITACOES_POR_ORIGEM)
        self._limitador.registrar_falha(chave_email)
        self._limitador.registrar_falha(chave_origem)

        usuario = self._usuarios.buscar_por_email(email_normalizado)
        if usuario is None:
            return None

        token = secrets.token_urlsafe(32)
        hash_token = hashlib.sha256(token.encode("utf-8")).hexdigest()
        self._tokens.revogar_do_usuario(usuario.id)
        self._tokens.salvar(
            TokenRedefinicaoSenha(
                usuario_id=usuario.id,
                hash_token=hash_token,
                expira_em=agora_utc() + timedelta(minutes=self._expira_em_minutos),
            )
        )

        link = f"{self._frontend_url}/redefinir-senha#token={quote(token)}"
        texto = (
            f"Olá, {usuario.nome}.\n\n"
            "Recebemos um pedido para redefinir a senha da sua conta. "
            f"Use este link em até {self._expira_em_minutos} minutos:\n\n"
            f"{link}\n\n"
            "Se você não pediu a redefinição, ignore esta mensagem."
        )
        return usuario.email, "Redefinição de senha", texto

    def enviar_email(self, para: str, assunto: str, texto: str) -> None:
        """Envia em segundo plano para que a resposta pública não dependa do provedor."""
        try:
            self._enviador.enviar(para, assunto, texto)
        except EmailNaoEnviado as erro:
            causa = erro.__cause__
            logger.error(
                "Falha ao enviar e-mail de redefinição (%s).",
                type(causa).__name__ if causa else type(erro).__name__,
            )

    def redefinir(self, token: str, senha_nova: str, origem: str) -> None:
        """Troca a senha uma única vez e remove o token na mesma transação."""
        chave_origem = f"redefinicao:confirmacao:{origem}"
        self._limitador.verificar(chave_origem, MAXIMO_TENTATIVAS_DE_CONFIRMACAO)
        self._limitador.registrar_falha(chave_origem)

        hash_token = hashlib.sha256(token.encode("utf-8")).hexdigest()
        registro = self._tokens.buscar_por_hash(hash_token)
        if registro is None:
            raise TokenRedefinicaoInvalido()

        expira_em = registro.expira_em
        if expira_em.tzinfo is None:
            expira_em = expira_em.replace(tzinfo=timezone.utc)
        if expira_em <= agora_utc():
            raise TokenRedefinicaoInvalido()

        usuario = self._usuarios.buscar_por_id(registro.usuario_id)
        if usuario is None:
            raise TokenRedefinicaoInvalido()

        usuario.definir_senha(senha_nova, self._hasher)
        if not self._tokens.consumir(hash_token):
            raise TokenRedefinicaoInvalido()
        self._usuarios.salvar(usuario)
        self._limitador.limpar(chave_origem)

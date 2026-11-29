"""Operações de autenticação: entrar e reconhecer quem está logado.

Como todo serviço, não conhece HTTP: não sabe o que é cookie nem código de status.
Devolve dados e levanta exceções de domínio.
"""

from __future__ import annotations

from app.core.exceptions import CredenciaisInvalidas, SessaoInvalida
from app.core.limitador import LimitadorDeTentativas
from app.core.security import HashDeSenha, hash_falso
from app.core.tokens import EmissorDeToken
from app.models import Usuario
from app.repositories import UsuarioRepositorio

# Falhas toleradas dentro da janela do limitador (15 minutos):
MAXIMO_FALHAS_POR_EMAIL = 5  # protege uma conta contra quem tenta adivinhar a senha dela
MAXIMO_FALHAS_POR_ORIGEM = 20  # protege o sistema contra quem testa muitos e-mails


class AutenticacaoServico:
    """Login e verificação de sessão."""

    def __init__(
        self,
        repositorio: UsuarioRepositorio,
        hasher: HashDeSenha,
        emissor: EmissorDeToken,
        limitador: LimitadorDeTentativas,
    ) -> None:
        self._repositorio = repositorio
        self._hasher = hasher
        self._emissor = emissor
        self._limitador = limitador

    def entrar(self, email: str, senha: str, origem: str) -> tuple[Usuario, str]:
        """Confere e-mail e senha e devolve (usuário, token de sessão).

        `origem` identifica quem está tentando (a camada HTTP passa o endereço IP).
        É só um texto para o limitador; o serviço não sabe de onde ele vem.

        Raises:
            MuitasTentativas: se esta conta ou esta origem falhou demais há pouco.
            CredenciaisInvalidas: e-mail inexistente OU senha errada (mesma mensagem).
        """
        chave_email = f"email:{Usuario.normalizar_email(email)}"
        chave_origem = f"origem:{origem}"

        # 1) Limite ANTES de qualquer conta: quem está bloqueado nem gasta o bcrypt.
        self._limitador.verificar(chave_email, MAXIMO_FALHAS_POR_EMAIL)
        self._limitador.verificar(chave_origem, MAXIMO_FALHAS_POR_ORIGEM)

        usuario = self._repositorio.buscar_por_email(email)

        # 2) Sempre faz UMA conferência de senha, mesmo sem usuário, para o tempo de
        #    resposta não revelar se o e-mail existe (veja hash_falso).
        if usuario is None:
            self._hasher.verificar(senha, hash_falso())
            confere = False
        else:
            confere = usuario.senha_confere(senha, self._hasher)

        if not confere:
            self._limitador.registrar_falha(chave_email)
            self._limitador.registrar_falha(chave_origem)
            raise CredenciaisInvalidas()

        # 3) Deu certo: zera as falhas desta conta e emite o token.
        self._limitador.limpar(chave_email)
        return usuario, self._emissor.emitir(usuario.id)

    def usuario_da_sessao(self, token: str | None) -> Usuario:
        """Devolve o usuário dono do token de sessão.

        O usuário é lido do banco A CADA requisição (o token só guarda o id). Assim,
        mudar o papel de alguém ou apagar a conta vale imediatamente.

        Raises:
            SessaoInvalida: sem token, token vencido/adulterado ou usuário que não existe mais.
        """
        if not token:
            raise SessaoInvalida("Você precisa entrar na sua conta.")

        usuario_id = self._emissor.validar(token)
        if usuario_id is None:
            raise SessaoInvalida()

        usuario = self._repositorio.buscar_por_id(usuario_id)
        if usuario is None:
            raise SessaoInvalida()
        return usuario

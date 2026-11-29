"""Operações de cadastro de usuários."""

from __future__ import annotations

from app.core.exceptions import EmailJaCadastrado
from app.core.papeis import PAPEL_CLIENTE
from app.core.security import HashDeSenha
from app.models import Usuario
from app.repositories import UsuarioRepositorio


class UsuarioServico:
    """Operações de cadastro de usuários."""

    def __init__(self, repositorio: UsuarioRepositorio, hasher: HashDeSenha) -> None:
        self._repositorio = repositorio
        self._hasher = hasher

    def cadastrar(
        self, nome: str, email: str, senha: str, papel: str = PAPEL_CLIENTE
    ) -> Usuario:
        """Cadastra um usuário com a senha protegida por hash.

        O `papel` só é informado por código de confiança (o script que cria o
        administrador). A rota pública NÃO o repassa: quem se cadastra pelo site
        é sempre cliente.

        Raises:
            EmailJaCadastrado: se o e-mail já estiver em uso (RN-01).
        """
        if self._repositorio.email_existe(email):
            raise EmailJaCadastrado()

        usuario = Usuario(nome=nome, email=email, papel=papel)
        usuario.definir_senha(senha, self._hasher)  # RN-05
        return self._repositorio.salvar(usuario)

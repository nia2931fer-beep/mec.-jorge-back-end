"""Acesso aos tokens de redefinição de senha."""

from __future__ import annotations

from app.models import TokenRedefinicaoSenha
from app.repositories.base import RepositorioBase


class TokenRedefinicaoSenhaRepositorio(RepositorioBase[TokenRedefinicaoSenha]):
    """Persiste, invalida e consome tokens de redefinição."""

    @property
    def modelo(self) -> type[TokenRedefinicaoSenha]:
        return TokenRedefinicaoSenha

    def buscar_por_hash(self, hash_token: str) -> TokenRedefinicaoSenha | None:
        return (
            self._sessao.query(TokenRedefinicaoSenha)
            .filter(TokenRedefinicaoSenha.hash_token == hash_token)
            .first()
        )

    def revogar_do_usuario(self, usuario_id: int) -> None:
        self._sessao.query(TokenRedefinicaoSenha).filter(
            TokenRedefinicaoSenha.usuario_id == usuario_id
        ).delete(synchronize_session=False)

    def consumir(self, hash_token: str) -> bool:
        removidos = (
            self._sessao.query(TokenRedefinicaoSenha)
            .filter(TokenRedefinicaoSenha.hash_token == hash_token)
            .delete(synchronize_session=False)
        )
        return removidos == 1

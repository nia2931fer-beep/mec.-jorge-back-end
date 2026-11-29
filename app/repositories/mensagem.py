"""Acesso aos dados de mensagens de contato."""

from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Query

from app.models import Mensagem
from app.repositories.base import RepositorioBase


class MensagemRepositorio(RepositorioBase[Mensagem]):
    """Acesso aos dados de mensagens de contato."""

    @property
    def modelo(self) -> type[Mensagem]:
        return Mensagem

    @staticmethod
    def _filtrar(consulta: Query, lida: bool | None) -> Query:
        """Aplica o filtro de lidas/não lidas, quando pedido (`None` = todas)."""
        if lida is None:
            return consulta
        return consulta.filter(Mensagem.lida == lida)

    def listar(self, *, lida: bool | None, limite: int, deslocamento: int) -> list[Mensagem]:
        """Devolve uma página de mensagens, das mais novas para as mais antigas.

        O `id` desempata mensagens criadas no mesmo instante: sem ele, a ordem
        entre elas ficaria à escolha do banco.
        """
        consulta = self._filtrar(self._sessao.query(Mensagem), lida)
        return (
            consulta.order_by(Mensagem.criado_em.desc(), Mensagem.id.desc())
            .offset(deslocamento)
            .limit(limite)
            .all()
        )

    def contar(self, *, lida: bool | None = None) -> int:
        """Conta as mensagens (todas, só as lidas ou só as não lidas)."""
        consulta = self._filtrar(self._sessao.query(func.count(Mensagem.id)), lida)
        return consulta.scalar() or 0

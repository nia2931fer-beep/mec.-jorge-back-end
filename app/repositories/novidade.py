"""Acesso aos dados das novidades."""

from __future__ import annotations

from datetime import datetime

from app.models import Novidade
from app.repositories.base import RepositorioBase


class NovidadeRepositorio(RepositorioBase[Novidade]):
    """Acesso aos dados de novidades."""

    @property
    def modelo(self) -> type[Novidade]:
        return Novidade

    def listar_publicadas(
        self, agora: datetime, tipo: str | None = None, limite: int = 20, deslocamento: int = 0
    ) -> list[Novidade]:
        """O que o cliente pode ver: ATIVAS e com `published_at` já chegado, das mais novas às mais antigas."""
        consulta = (
            self._sessao.query(Novidade)
            .filter(Novidade.active.is_(True))
            .filter(Novidade.published_at <= agora)  # agendadas ficam de fora
        )
        if tipo:
            consulta = consulta.filter(Novidade.kind == tipo)
        return (
            consulta.order_by(Novidade.published_at.desc(), Novidade.id.desc())  # id desempata
            .limit(limite)
            .offset(deslocamento)
            .all()
        )

    def listar_todas(self) -> list[Novidade]:
        """Todas, inclusive escondidas e agendadas (o painel precisa enxergar tudo)."""
        return (
            self._sessao.query(Novidade)
            .order_by(Novidade.published_at.desc(), Novidade.id.desc())
            .all()
        )

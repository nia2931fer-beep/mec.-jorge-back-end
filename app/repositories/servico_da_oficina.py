"""Acesso aos dados dos serviços da oficina."""

from __future__ import annotations

from sqlalchemy import func

from app.models import ServicoDaOficina
from app.repositories.base import RepositorioBase


class ServicoDaOficinaRepositorio(RepositorioBase[ServicoDaOficina]):
    """Acesso aos dados de serviços."""

    @property
    def modelo(self) -> type[ServicoDaOficina]:
        return ServicoDaOficina

    def listar_ativos(self) -> list[ServicoDaOficina]:
        """Serviços visíveis no site, em ordem estável (por id)."""
        return (
            self._sessao.query(ServicoDaOficina)
            .filter(ServicoDaOficina.active.is_(True))
            .order_by(ServicoDaOficina.id)
            .all()
        )

    def listar_todos(self) -> list[ServicoDaOficina]:
        """Todos, inclusive os escondidos (o painel precisa deles para reativar)."""
        return self._sessao.query(ServicoDaOficina).order_by(ServicoDaOficina.id).all()

    def contar(self) -> int:
        """Quantos serviços existem (usado pelo seed para não duplicar)."""
        return self._sessao.query(func.count(ServicoDaOficina.id)).scalar() or 0

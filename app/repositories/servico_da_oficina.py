"""Acesso aos dados dos serviços da oficina."""

from __future__ import annotations

from sqlalchemy import func, or_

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

    def buscar_publicos(self, termo: str) -> list[ServicoDaOficina]:
        """Busca serviços ativos em título, descrição ou detalhes."""
        padrao = _padrao_de_busca(termo)
        return (
            self._sessao.query(ServicoDaOficina)
            .filter(
                ServicoDaOficina.active.is_(True),
                or_(
                    ServicoDaOficina.title.ilike(padrao, escape="\\"),
                    ServicoDaOficina.description.ilike(padrao, escape="\\"),
                    ServicoDaOficina.details.ilike(padrao, escape="\\"),
                ),
            )
            .order_by(ServicoDaOficina.id)
            .all()
        )

    def contar(self) -> int:
        """Quantos serviços existem (usado pelo seed para não duplicar)."""
        return self._sessao.query(func.count(ServicoDaOficina.id)).scalar() or 0


def _padrao_de_busca(termo: str) -> str:
    """Escapa curingas SQL para que a busca trate a entrada como texto literal."""
    literal = termo.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{literal}%"

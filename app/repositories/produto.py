"""Acesso aos dados do catálogo de produtos."""

from __future__ import annotations

from sqlalchemy import func

from app.models import Produto
from app.repositories.base import RepositorioBase


class ProdutoRepositorio(RepositorioBase[Produto]):
    """Acesso aos dados de produtos."""

    @property
    def modelo(self) -> type[Produto]:
        return Produto

    def listar_ativos(self) -> list[Produto]:
        """Produtos visíveis no site, em ordem estável (por id)."""
        return (
            self._sessao.query(Produto)
            .filter(Produto.active.is_(True))
            .order_by(Produto.id)
            .all()
        )

    def listar_todos(self) -> list[Produto]:
        """Todos os produtos, inclusive os escondidos (o painel precisa deles para reativar)."""
        return self._sessao.query(Produto).order_by(Produto.id).all()

    def contar(self) -> int:
        """Quantos produtos existem (usado pelo seed para não duplicar)."""
        return self._sessao.query(func.count(Produto.id)).scalar() or 0

"""Acesso aos dados do catálogo de produtos."""

from __future__ import annotations

from sqlalchemy import func, or_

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

    def buscar_publicos(self, termo: str) -> list[Produto]:
        """Busca produtos ativos em nome, marca, categoria ou descrição."""
        padrao = _padrao_de_busca(termo)
        return (
            self._sessao.query(Produto)
            .filter(
                Produto.active.is_(True),
                or_(
                    Produto.name.ilike(padrao, escape="\\"),
                    Produto.brand.ilike(padrao, escape="\\"),
                    Produto.category.ilike(padrao, escape="\\"),
                    Produto.description.ilike(padrao, escape="\\"),
                ),
            )
            .order_by(Produto.id)
            .all()
        )

    def contar(self) -> int:
        """Quantos produtos existem (usado pelo seed para não duplicar)."""
        return self._sessao.query(func.count(Produto.id)).scalar() or 0


def _padrao_de_busca(termo: str) -> str:
    """Escapa curingas SQL para que a busca trate a entrada como texto literal."""
    literal = termo.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{literal}%"

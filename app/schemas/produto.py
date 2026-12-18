"""Contrato JSON dos produtos.

Saída pública = EXATAMENTE os campos que o front lê: id, name, brand, category,
description e image. Qualquer outro formato vira erro 502 na tela do site.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator

from app.schemas.base import EsquemaDeEntrada, EsquemaDeSaida

CAMPOS_DE_TEXTO = ("name", "brand", "category", "section", "description")


def _sem_espacos_nas_pontas(valor: Any) -> Any:
    """Tira os espaços do começo e do fim (só de texto; outros tipos passam direto)."""
    return valor.strip() if isinstance(valor, str) else valor


class ProdutoCreate(EsquemaDeEntrada):
    """Dados para cadastrar um produto. Não tem preço (regra do cliente) nem foto (rota própria)."""

    name: str = Field(min_length=1, max_length=120)
    brand: str = Field(default="A definir", max_length=60)
    category: str = Field(min_length=1, max_length=60)
    # Seção (Dia 14): em qual prateleira do site o produto aparece. Vazia = "Outros".
    section: str = Field(default="Outros", max_length=60)
    description: str = Field(default="", max_length=500)

    # mode="before": roda ANTES dos limites acima. Assim "   " vira "" e é barrado
    # pelo min_length=1, em vez de passar como um nome de três espaços.
    @field_validator(*CAMPOS_DE_TEXTO, mode="before")
    @classmethod
    def _tirar_espacos(cls, valor: Any) -> Any:
        return _sem_espacos_nas_pontas(valor)


class ProdutoUpdate(EsquemaDeEntrada):
    """Dados para editar um produto. TUDO é opcional: só o que for enviado é alterado."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    brand: str | None = Field(default=None, max_length=60)
    category: str | None = Field(default=None, min_length=1, max_length=60)
    section: str | None = Field(default=None, max_length=60)
    description: str | None = Field(default=None, max_length=500)
    active: bool | None = None

    @field_validator(*CAMPOS_DE_TEXTO, mode="before")
    @classmethod
    def _tirar_espacos(cls, valor: Any) -> Any:
        return _sem_espacos_nas_pontas(valor)


class ProdutoOut(EsquemaDeSaida):
    """Saída PÚBLICA: exatamente o que o front lê. `image` já sai como URL completa."""

    id: int
    name: str
    brand: str
    category: str
    section: str
    description: str
    image: str


class ProdutoAdminOut(ProdutoOut):
    """Saída do PAINEL: acrescenta se o produto está ativo (visível no site)."""

    active: bool

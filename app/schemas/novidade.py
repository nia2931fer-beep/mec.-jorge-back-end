"""Contrato JSON das novidades.

Saída para o cliente: id, title, summary, body, kind, image (URL completa), publishedAt.
O painel recebe também `active`. Na entrada, a data pode vir como `publishedAt`.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator

from app.schemas.base import DataHoraUTC, EsquemaDeEntrada, EsquemaDeSaida

CAMPOS_DE_TEXTO = ("title", "summary", "body", "kind")


def _sem_espacos_nas_pontas(valor: Any) -> Any:
    return valor.strip() if isinstance(valor, str) else valor


class NovidadeCreate(EsquemaDeEntrada):
    """Dados para cadastrar uma novidade (a foto vai por outra rota)."""

    title: str = Field(min_length=1, max_length=120)
    summary: str = Field(default="", max_length=300)
    body: str = Field(default="", max_length=5000)
    kind: str = Field(default="novidade", max_length=20)  # a lista válida é conferida na entidade
    # None = publicar agora. Data futura = agendada.
    published_at: DataHoraUTC | None = None

    @field_validator(*CAMPOS_DE_TEXTO, mode="before")
    @classmethod
    def _tirar_espacos(cls, valor: Any) -> Any:
        return _sem_espacos_nas_pontas(valor)


class NovidadeUpdate(EsquemaDeEntrada):
    """Dados para editar. TUDO é opcional: só o que for enviado muda."""

    title: str | None = Field(default=None, min_length=1, max_length=120)
    summary: str | None = Field(default=None, max_length=300)
    body: str | None = Field(default=None, max_length=5000)
    kind: str | None = Field(default=None, max_length=20)
    published_at: DataHoraUTC | None = None
    active: bool | None = None

    @field_validator(*CAMPOS_DE_TEXTO, mode="before")
    @classmethod
    def _tirar_espacos(cls, valor: Any) -> Any:
        return _sem_espacos_nas_pontas(valor)


class NovidadeOut(EsquemaDeSaida):
    """Saída para o cliente logado. `image` já sai como URL completa."""

    id: int
    title: str
    summary: str
    body: str
    kind: str
    image: str
    published_at: DataHoraUTC


class NovidadeAdminOut(NovidadeOut):
    """Saída do painel: acrescenta se a novidade está ativa."""

    active: bool

"""Contrato JSON dos serviços da oficina.

Saída pública: id, title, description, details, icon.
O painel recebe também `active`.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator

from app.schemas.base import EsquemaDeEntrada, EsquemaDeSaida

CAMPOS_DE_TEXTO = ("title", "description", "details", "icon")


def _sem_espacos_nas_pontas(valor: Any) -> Any:
    return valor.strip() if isinstance(valor, str) else valor


class ServicoCreate(EsquemaDeEntrada):
    """Dados para cadastrar um serviço."""

    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=500)
    details: str = Field(default="", max_length=4000)
    # A lista de ícones válidos é conferida na entidade (mensagem "Escolha um ícone da lista.").
    icon: str = Field(default="wrench", max_length=30)

    # mode="before": tira os espaços ANTES dos limites, então "   " vira "" e é barrado.
    @field_validator(*CAMPOS_DE_TEXTO, mode="before")
    @classmethod
    def _tirar_espacos(cls, valor: Any) -> Any:
        return _sem_espacos_nas_pontas(valor)


class ServicoUpdate(EsquemaDeEntrada):
    """Dados para editar um serviço. TUDO é opcional: só o que for enviado muda."""

    title: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    details: str | None = Field(default=None, max_length=4000)
    icon: str | None = Field(default=None, max_length=30)
    active: bool | None = None

    @field_validator(*CAMPOS_DE_TEXTO, mode="before")
    @classmethod
    def _tirar_espacos(cls, valor: Any) -> Any:
        return _sem_espacos_nas_pontas(valor)


class ServicoOut(EsquemaDeSaida):
    """Saída pública."""

    id: int
    title: str
    description: str
    details: str
    icon: str


class ServicoAdminOut(ServicoOut):
    """Saída do painel: acrescenta se o serviço está ativo (visível no site)."""

    active: bool

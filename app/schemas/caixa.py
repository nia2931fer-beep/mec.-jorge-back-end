"""Contrato JSON do caixa.

O dinheiro SAI da API em reais (ex.: 100.5) e ENTRA em reais com até 2 casas decimais.
Por dentro tudo é guardado em centavos inteiros (veja app/core/caixa.py).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import Field, field_validator

from app.core.caixa import Tipo
from app.schemas.base import DataHoraUTC, EsquemaDeEntrada, EsquemaDeSaida


class MovimentoCreate(EsquemaDeEntrada):
    """Dados para fazer um lançamento no caixa."""

    tipo: Tipo
    # Decimal (e não float): "100.10" chega exato. max_digits/decimal_places barram "10.123" e números gigantes.
    valor: Decimal = Field(ge=0, max_digits=9, decimal_places=2)
    descricao: str = Field(default="", max_length=200)

    @field_validator("descricao", mode="before")
    @classmethod
    def _tirar_espacos(cls, valor: Any) -> Any:
        return valor.strip() if isinstance(valor, str) else valor


class CancelamentoIn(EsquemaDeEntrada):
    """Dados para cancelar um lançamento: o motivo é obrigatório (fica no registro)."""

    motivo: str = Field(min_length=3, max_length=200)

    @field_validator("motivo", mode="before")
    @classmethod
    def _tirar_espacos(cls, valor: Any) -> Any:
        return valor.strip() if isinstance(valor, str) else valor


class MovimentoOut(EsquemaDeSaida):
    """Um lançamento, como o painel o vê."""

    id: int
    tipo: Tipo
    tipo_rotulo: str            # "Abertura de caixa", "Saída de dinheiro"...
    valor: float
    descricao: str
    dia: date
    criado_em: DataHoraUTC
    usuario_nome: str
    cancelado: bool
    cancelado_em: DataHoraUTC | None
    cancelado_por: str
    motivo_cancelamento: str
    saldo_apos: float | None    # saldo do caixa logo depois deste lançamento
    esperado: float | None      # só no fechamento
    diferenca: float | None     # só no fechamento: contado − esperado (sobra +, falta −)


class TotaisOut(EsquemaDeSaida):
    aberturas: float
    entradas: float
    saidas: float
    fechamentos: float
    esperado: float
    diferenca: float
    qtd_fechamentos: int


class SemanaOut(EsquemaDeSaida):
    numero: int
    inicio: date
    fim: date
    totais: TotaisOut
    movimentos: list[MovimentoOut]


class MesOut(EsquemaDeSaida):
    """O mês inteiro, dividido em semanas (é o que a tela e o Excel mostram)."""

    mes: str                    # "2026-12"
    titulo: str                 # "Dezembro de 2026"
    semanas: list[SemanaOut]


class SituacaoOut(EsquemaDeSaida):
    """Como o caixa está agora. O painel usa para saber o que o botão pode fazer."""

    aberto: bool
    saldo: float                # saldo esperado (0 se fechado)
    aberto_desde: DataHoraUTC | None
    tipos_permitidos: list[Tipo]

"""Contrato JSON do cancelamento de lembretes."""

from pydantic import Field

from app.schemas.base import EsquemaDeEntrada, EsquemaDeSaida


class CancelarLembretesIn(EsquemaDeEntrada):
    """O token que vem no link do e-mail."""

    token: str = Field(min_length=10, max_length=2000)


class ConfirmacaoOut(EsquemaDeSaida):
    """Resposta simples de confirmação."""

    mensagem: str

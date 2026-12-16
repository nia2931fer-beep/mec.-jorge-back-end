"""Utilitários de data e hora usados em mais de uma camada."""

from datetime import datetime, timezone


def agora_utc() -> datetime:
    """Devolve a data e hora atual em UTC, com timezone definido.
    """
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------
# Dia 12 (caixa): o "dia do caixa" é o dia no BRASIL, não o dia em UTC.
# Sem isto, um lançamento feito às 21h (horário de Brasília) cairia no dia seguinte,
# porque o servidor (Render) conta o tempo em UTC.
# ---------------------------------------------------------------------
from datetime import date  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

# No Windows o Python não traz a base de fusos: por isso o requirements.txt tem o pacote `tzdata`.
FUSO_BRASIL = ZoneInfo("America/Sao_Paulo")


def hoje_no_brasil() -> date:
    """A data de hoje no horário de Brasília."""
    return datetime.now(FUSO_BRASIL).date()


def para_horario_brasil(momento: datetime) -> datetime:
    """Converte um instante (guardado em UTC) para o horário de Brasília.

    O SQLite devolve datas SEM fuso; nesse caso elas são tratadas como UTC,
    que é como foram gravadas.
    """
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    return momento.astimezone(FUSO_BRASIL)

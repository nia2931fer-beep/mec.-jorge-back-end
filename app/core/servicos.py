"""Catálogo dos serviços da oficina e o prazo de cada lembrete.

PARA MUDAR UM PRAZO, É AQUI. Nenhum outro arquivo guarda esses números.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Servico(str, Enum):
    """Serviços que o cliente pode escolher no formulário de contato.

    O valor (texto à direita) é o que viaja no JSON e fica gravado no banco.
    """

    TROCA_DE_OLEO = "troca_de_oleo"
    REVISAO = "revisao"
    FREIOS = "freios"
    ALINHAMENTO = "alinhamento"
    OUTRO = "outro"


@dataclass(frozen=True)
class DadosDoServico:
    """Como o serviço aparece nos e-mails e de quanto em quanto tempo se repete."""

    nome: str  # em minúsculas, para caber no meio da frase do e-mail
    meses_para_lembrar: int | None  # None = este serviço não gera lembrete


CATALOGO: dict[Servico, DadosDoServico] = {
    Servico.TROCA_DE_OLEO: DadosDoServico("troca de óleo", 6),
    Servico.REVISAO: DadosDoServico("revisão geral", 12),
    Servico.FREIOS: DadosDoServico("revisão dos freios", 12),
    Servico.ALINHAMENTO: DadosDoServico("alinhamento e balanceamento", 12),
    Servico.OUTRO: DadosDoServico("outro serviço", None),
}


def dados_do_servico(codigo: str) -> DadosDoServico | None:
    """Busca os dados pelo código gravado no banco. Código desconhecido devolve `None`."""
    try:
        return CATALOGO[Servico(codigo)]
    except (ValueError, KeyError):
        return None

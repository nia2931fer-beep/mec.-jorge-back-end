"""Regra pura de "quem está na hora de receber um lembrete".

É PURA de propósito: não conhece banco, e-mail nem HTTP. Recebe mensagens e uma
data e devolve as que vencem. Por isso dá para testar sem nada instalado.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core.servicos import dados_do_servico

# Um "mês" para lembrete é 30 dias: simples e previsível (6 meses = 180 dias).
DIAS_POR_MES = 30


def em_utc(momento: datetime) -> datetime:
    """Garante fuso UTC. O SQLite devolve datas sem fuso; tratamos como UTC."""
    if momento.tzinfo is None:
        return momento.replace(tzinfo=timezone.utc)
    return momento.astimezone(timezone.utc)


def escolher_devidos(mensagens: Iterable[Any], agora: datetime) -> list[Any]:
    """Devolve as mensagens cujo lembrete já deve ser enviado, das mais antigas às mais novas.

    As regras, na ordem:
      1. Para cada par (e-mail, serviço) vale só o pedido MAIS RECENTE. Se o cliente
         pediu de novo, o pedido antigo deixa de contar.
      2. Esse pedido precisa ter o aceite de lembretes (quem cancelou não recebe).
      3. O serviço precisa ter prazo (o "outro serviço" não tem).
      4. Não pode já ter recebido o lembrete.
      5. Já precisa ter passado o prazo do serviço.

    Cada mensagem precisa ter: id, email, servico, criado_em, aceita_lembretes e
    lembrete_enviado_em.
    """
    agora = em_utc(agora)

    # Regra 1: guarda só o pedido mais recente de cada par (e-mail, serviço).
    mais_recentes: dict[tuple[str, str], Any] = {}
    for mensagem in mensagens:
        if not mensagem.email or not mensagem.servico:
            continue
        chave = (mensagem.email, mensagem.servico)
        atual = mais_recentes.get(chave)
        if atual is None or _ordem(mensagem) > _ordem(atual):
            mais_recentes[chave] = mensagem

    devidos = []
    for mensagem in mais_recentes.values():
        dados = dados_do_servico(mensagem.servico)
        if dados is None or dados.meses_para_lembrar is None:  # regra 3
            continue
        if not mensagem.aceita_lembretes:  # regra 2
            continue
        if mensagem.lembrete_enviado_em is not None:  # regra 4
            continue
        prazo = timedelta(days=DIAS_POR_MES * dados.meses_para_lembrar)
        if agora - em_utc(mensagem.criado_em) >= prazo:  # regra 5
            devidos.append(mensagem)

    return sorted(devidos, key=_ordem)


def _ordem(mensagem: Any) -> tuple[datetime, int]:
    """Chave de ordenação: data e, em caso de empate, o id."""
    return em_utc(mensagem.criado_em), mensagem.id

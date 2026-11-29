"""Contrato JSON das mensagens de contato."""

from pydantic import Field

from app.core.servicos import Servico
from app.schemas.base import DataHoraUTC, EsquemaDeEntrada, EsquemaDeSaida


class MensagemCreate(EsquemaDeEntrada):
    """Dados recebidos do formulário de contato.

    Os limites aqui barram o óbvio com mensagem em português; as regras de verdade
    (nome sem só espaços, telefone com DDD...) ficam na entidade `Mensagem`.
    """

    nome: str = Field(min_length=2, max_length=120)
    telefone: str = Field(min_length=10, max_length=20)  # aceita máscara e "+55"
    texto: str = Field(min_length=5, max_length=2000)
    # ARMADILHA ANTI-ROBÔ: o site manda este campo escondido e vazio. Pessoa nunca
    # o preenche; robô que preenche todos os campos entrega a si mesmo.
    website: str = Field(default="", max_length=200)
    # Lembretes (Dia 6): tudo opcional. O formato do e-mail é conferido na entidade.
    email: str | None = Field(default=None, max_length=180)
    servico: Servico | None = None  # um dos códigos de app/core/servicos.py
    aceita_lembretes: bool = False


class MensagemRecebida(EsquemaDeSaida):
    """Resposta pública do envio. Não devolve nada interno (id, telefone...)."""

    mensagem: str = "Recebemos sua mensagem. Em breve entraremos em contato."


class MensagemOut(EsquemaDeSaida):
    """Uma mensagem, como o administrador a vê no painel."""

    id: int
    nome: str
    telefone: str
    texto: str
    lida: bool
    criado_em: DataHoraUTC
    email: str | None
    servico: str | None
    aceita_lembretes: bool


class PaginaDeMensagens(EsquemaDeSaida):
    """Uma página da lista de mensagens, com o total para o painel montar a paginação."""

    itens: list[MensagemOut]
    total: int
    pagina: int
    por_pagina: int


class ContagemOut(EsquemaDeSaida):
    """Um número (ex.: quantas mensagens não lidas)."""

    total: int

"""Seções da página Produtos ("prateleiras": Óleos de motor, Fluidos, Filtros...).

A SEÇÃO é diferente da CATEGORIA:
  - categoria  = grupo grande, usado no filtro "Categoria" (ex.: "Óleos e Fluidos");
  - seção      = a prateleira específica onde o produto aparece (ex.: "Óleos de motor").

Este arquivo só tem regras PURAS (sem banco, sem HTTP), por isso é fácil de testar.
"""

from __future__ import annotations

import unicodedata

# Produto sem seção cai aqui; no site a prateleira "Outros" fica sempre por último.
SECAO_PADRAO = "Outros"

# Sugestões iniciais (o admin pode digitar uma seção nova a qualquer momento).
SECOES_SUGERIDAS = ("Óleos de motor", "Fluidos", "Filtros", "Freios", "Suspensão", "Elétrica")

# Palavra encontrada no nome/categoria -> seção. A ORDEM IMPORTA: vale a primeira que bater.
# "fluido de freio" tem "freio" E "fluido": como "fluido" vem antes, ele vai para Fluidos.
_REGRAS = (
    (("fluido", "agua desmineralizada", "aditivo", "arrefecimento", "limpa contato"), "Fluidos"),
    (("oleo", "lubrificante"), "Óleos de motor"),
    (("filtro",), "Filtros"),
    (("freio", "pastilha", "disco", "lona"), "Freios"),
    (("amortecedor", "suspensao", "mola"), "Suspensão"),
    (("bateria", "vela", "eletrica", "lampada"), "Elétrica"),
)


def _sem_acento(texto: str) -> str:
    """'Óleo' -> 'oleo' (minúsculo e sem acento), para comparar sem se preocupar com a grafia."""
    decomposto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn")


def _procurar(texto: str) -> str | None:
    """Primeira seção cuja palavra-chave aparece no texto (ou None)."""
    limpo = _sem_acento(texto)
    for palavras, secao in _REGRAS:
        if any(palavra in limpo for palavra in palavras):
            return secao
    return None


def sugerir_secao(nome: str, categoria: str = "") -> str:
    """Chuta a seção de um produto pelo NOME; se o nome não ajudar, tenta a categoria.

    O nome vem primeiro de propósito: a categoria "Óleos e Fluidos" tem a palavra
    "fluidos", e o "Óleo 15W40" não pode ir para a prateleira de Fluidos por causa dela.
    Sem palpite, devolve "Outros".

    Só serve para ORGANIZAR os produtos que já existiam (script organizar_secoes);
    depois disso quem manda é o admin, no formulário do produto.
    """
    return _procurar(nome) or _procurar(categoria) or SECAO_PADRAO

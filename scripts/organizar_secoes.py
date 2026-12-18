"""Põe os produtos que já existem nas seções certas da página Produtos.

Uso, na raiz do projeto, com o venv ativo:

    python -m scripts.organizar_secoes          # só MOSTRA o que faria (nada é gravado)
    python -m scripts.organizar_secoes --gravar # grava de verdade

Regras (veja app/core/secoes.py): "Óleo 15W40" -> Óleos de motor, "Fluido de freio DOT 3"
-> Fluidos, "Filtro de ar" -> Filtros, "Pastilha de freio" -> Freios... Sem palpite = "Outros".

SEGURO: só mexe em produto que ainda está em "Outros" (não desfaz uma seção que você
escolheu à mão no painel) e é seguro repetir. Depois, ajuste o que quiser pelo painel.
"""

from __future__ import annotations

import sys

from app.core.secoes import SECAO_PADRAO, sugerir_secao
from app.db.database import SessionLocal, criar_tabelas
from app.repositories import ProdutoRepositorio


def main(argv: list[str]) -> int:
    gravar = "--gravar" in argv
    criar_tabelas()  # também acrescenta a coluna "section" se o banco ainda não tiver
    with SessionLocal() as sessao:
        repositorio = ProdutoRepositorio(sessao)
        mudou = 0
        for produto in repositorio.listar_todos():
            if produto.section != SECAO_PADRAO:
                continue  # já tem seção: respeita
            nova = sugerir_secao(produto.name, produto.category)
            if nova == SECAO_PADRAO:
                continue  # sem palpite: continua em "Outros"
            print(f"{produto.name!r:45} -> {nova}")
            if gravar:
                produto.atualizar(section=nova)
                repositorio.salvar(produto)
            mudou += 1
    if not mudou:
        print("Nada a organizar.")
    elif gravar:
        print(f"\n{mudou} produto(s) organizados.")
    else:
        print(f"\n{mudou} produto(s) seriam organizados. Rode de novo com --gravar para valer.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

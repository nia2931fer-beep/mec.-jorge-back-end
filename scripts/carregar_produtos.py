"""Carga inicial do catálogo: cadastra os 6 produtos que já existiam no site.

Uso, na raiz do projeto, com o venv ativo:

    python -m scripts.carregar_produtos

É SEGURO REPETIR: se a tabela já tiver produtos, o script não faz nada (não duplica).

As fotos destes 6 produtos já estão na pasta uploads/products/ (vieram de
public/products/ do front-end). Se você refizer a pasta, copie-as de novo:

    mkdir -p uploads/products
    cp ../mecanico-jorge-frontend/public/products/*.jpg uploads/products/
"""

from __future__ import annotations

import sys

from sqlalchemy.orm import Session

from app.db.database import SessionLocal, criar_tabelas
from app.models import Produto
from app.repositories import ProdutoRepositorio

# Os 6 produtos do db.json do front. Marca "A definir" = ainda sem marca; a Liliam
# pode preencher pelo painel quando ele existir. `image` é o caminho RELATIVO.
PRODUTOS_INICIAIS = [
    {"name": "Filtro de óleo", "brand": "Wega", "category": "Filtros", "section": "Filtros",
     "description": "Filtro de óleo para motores.", "image": "/uploads/products/filtro-oleo.jpg"},
    {"name": "Filtro de ar", "brand": "Tecfil", "category": "Filtros", "section": "Filtros",
     "description": "Filtro de ar do motor.", "image": "/uploads/products/filtro-ar.jpg"},
    {"name": "Pastilha de freio", "brand": "A definir", "category": "Freios", "section": "Freios",
     "description": "Jogo de pastilhas de freio.", "image": "/uploads/products/pastilha-freio.jpg"},
    {"name": "Óleo", "brand": "Gulf", "category": "Lubrificantes", "section": "Óleos de motor",
     "description": "Óleo lubrificante sintético.", "image": "/uploads/products/oleo.jpg"},
    {"name": "Amortecedor", "brand": "A definir", "category": "Suspensão", "section": "Suspensão",
     "description": "Amortecedor para suspensão.", "image": "/uploads/products/amortecedor.jpg"},
    {"name": "Bateria", "brand": "Moura", "category": "Elétrica", "section": "Elétrica",
     "description": "Bateria automotiva.", "image": "/uploads/products/bateria.jpg"},
]


def carregar(sessao: Session) -> int:
    """Cadastra os produtos iniciais se o catálogo estiver vazio. Devolve quantos criou (0 = já havia)."""
    repositorio = ProdutoRepositorio(sessao)
    if repositorio.contar() > 0:
        return 0
    for dados in PRODUTOS_INICIAIS:
        repositorio.salvar(Produto(**dados))
    return len(PRODUTOS_INICIAIS)


def main() -> int:
    criar_tabelas()  # garante que a tabela existe
    with SessionLocal() as sessao:
        criados = carregar(sessao)
    if criados:
        print(f"{criados} produtos criados.")
    else:
        print("A tabela já tem produtos; nada a fazer.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

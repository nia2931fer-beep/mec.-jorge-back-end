"""Pesquisa pública nos produtos e serviços ativos."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import obter_produto_servico, obter_servico_da_oficina_servico
from app.schemas import ResultadosBusca
from app.services import ProdutoServico, ServicoDaOficinaServico

router = APIRouter(prefix="/search", tags=["Pesquisa"])


@router.get(
    "",
    response_model=ResultadosBusca,
    summary="Pesquisar produtos e serviços ativos (público)",
    responses={422: {"description": "Termo de pesquisa inválido"}},
)
def pesquisar(
    q: Annotated[str, Query(min_length=2, max_length=100, description="Texto a pesquisar")],
    produtos: ProdutoServico = Depends(obter_produto_servico),
    servicos: ServicoDaOficinaServico = Depends(obter_servico_da_oficina_servico),
) -> ResultadosBusca:
    """Pesquisa sem login e nunca devolve itens escondidos do painel."""
    termo = " ".join(q.split())
    if len(termo) < 2:
        return ResultadosBusca(products=[], services=[])

    encontrados = produtos.buscar_publicos(termo)
    return ResultadosBusca(
        products=[
            {
                "id": produto.id,
                "name": produto.name,
                "brand": produto.brand,
                "category": produto.category,
                "description": produto.description,
                "image": produtos.url_da_imagem(produto.image),
            }
            for produto in encontrados
        ],
        services=[
            servico
            for servico in servicos.buscar_publicos(termo)
        ],
    )

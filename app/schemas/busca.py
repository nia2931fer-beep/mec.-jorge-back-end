"""Contrato JSON dos resultados da pesquisa pública."""

from app.schemas.produto import ProdutoOut
from app.schemas.servico_da_oficina import ServicoOut
from app.schemas.base import EsquemaDeSaida


class ResultadosBusca(EsquemaDeSaida):
    """Resultados divididos por catálogo para o front-end renderizar."""

    products: list[ProdutoOut]
    services: list[ServicoOut]

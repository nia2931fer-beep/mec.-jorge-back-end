"""Schemas Pydantic: o contrato de entrada e saída da API.

Aqui mora a tradução entre dois mundos de nomenclatura. O Python escreve
`criado_em`; o JSON que o front-end consome espera `criadoEm`. A conversão
acontece **na borda**, que é o lugar dela: o domínio fala Python idiomático e
estes schemas fazem a tradução automaticamente, pelo `alias_generator`.
`populate_by_name=True` mantém a compatibilidade: a API aceita tanto o nome em
camelCase quanto o nome em Python na entrada.
"""

from app.schemas.autenticacao import (
    LoginIn,
    RedefinirSenhaIn,
    SolicitarRedefinicaoSenhaIn,
)
from app.schemas.base import DataHoraUTC, EsquemaDeEntrada, EsquemaDeSaida
from app.schemas.busca import ResultadosBusca
from app.schemas.lembrete import CancelarLembretesIn, ConfirmacaoOut
from app.schemas.mensagem import (
    ContagemOut,
    MensagemCreate,
    MensagemOut,
    MensagemRecebida,
    PaginaDeMensagens,
)
from app.schemas.novidade import NovidadeAdminOut, NovidadeCreate, NovidadeOut, NovidadeUpdate
from app.schemas.produto import ProdutoAdminOut, ProdutoCreate, ProdutoOut, ProdutoUpdate
from app.schemas.servico_da_oficina import ServicoAdminOut, ServicoCreate, ServicoOut, ServicoUpdate
from app.schemas.usuario import PerfilUpdate, SenhaUpdate, UsuarioCreate, UsuarioOut

__all__ = [
    "CancelarLembretesIn",
    "ConfirmacaoOut",
    "ContagemOut",
    "DataHoraUTC",
    "EsquemaDeEntrada",
    "EsquemaDeSaida",
    "LoginIn",
    "MensagemCreate",
    "MensagemOut",
    "MensagemRecebida",
    "NovidadeAdminOut",
    "NovidadeCreate",
    "NovidadeOut",
    "NovidadeUpdate",
    "PaginaDeMensagens",
    "PerfilUpdate",
    "SenhaUpdate",
    "ProdutoAdminOut",
    "ProdutoCreate",
    "ProdutoOut",
    "ProdutoUpdate",
    "RedefinirSenhaIn",
    "ResultadosBusca",
    "ServicoAdminOut",
    "ServicoCreate",
    "ServicoOut",
    "ServicoUpdate",
    "SolicitarRedefinicaoSenhaIn",
    "UsuarioCreate",
    "UsuarioOut",
]

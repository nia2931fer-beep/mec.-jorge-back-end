"""Schemas Pydantic: o contrato de entrada e saída da API.

Aqui mora a tradução entre dois mundos de nomenclatura. O Python escreve
`criado_em`; o JSON que o front-end consome espera `criadoEm`. A conversão
acontece **na borda**, que é o lugar dela: o domínio fala Python idiomático e
estes schemas fazem a tradução automaticamente, pelo `alias_generator`.
`populate_by_name=True` mantém a compatibilidade: a API aceita tanto o nome em
camelCase quanto o nome em Python na entrada.
"""

from app.schemas.autenticacao import LoginIn
from app.schemas.base import DataHoraUTC, EsquemaDeEntrada, EsquemaDeSaida
from app.schemas.caixa import (
    CancelamentoIn,
    MesOut,
    MovimentoCreate,
    MovimentoOut,
    SemanaOut,
    SituacaoOut,
    TotaisOut,
)
from app.schemas.instagram import InstagramOut, PostOut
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
    "CancelamentoIn",
    "CancelarLembretesIn",
    "ConfirmacaoOut",
    "ContagemOut",
    "DataHoraUTC",
    "EsquemaDeEntrada",
    "EsquemaDeSaida",
    "InstagramOut",
    "LoginIn",
    "MensagemCreate",
    "MesOut",
    "MovimentoCreate",
    "MovimentoOut",
    "MensagemOut",
    "MensagemRecebida",
    "NovidadeAdminOut",
    "NovidadeCreate",
    "NovidadeOut",
    "NovidadeUpdate",
    "PaginaDeMensagens",
    "PostOut",
    "SemanaOut",
    "SituacaoOut",
    "TotaisOut",
    "PerfilUpdate",
    "SenhaUpdate",
    "ProdutoAdminOut",
    "ProdutoCreate",
    "ProdutoOut",
    "ProdutoUpdate",
    "ServicoAdminOut",
    "ServicoCreate",
    "ServicoOut",
    "ServicoUpdate",
    "UsuarioCreate",
    "UsuarioOut",
]

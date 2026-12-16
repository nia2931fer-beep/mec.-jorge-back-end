"""Repositórios: a única camada que conversa com o banco de dados.

A regra é: serviço não sabe SQL, rota não sabe banco. Quem precisa de dados
pede a um repositório.
"""

from app.repositories.base import RepositorioBase
from app.repositories.mensagem import MensagemRepositorio
from app.repositories.movimento_de_caixa import MovimentoDeCaixaRepositorio
from app.repositories.novidade import NovidadeRepositorio
from app.repositories.produto import ProdutoRepositorio
from app.repositories.servico_da_oficina import ServicoDaOficinaRepositorio
from app.repositories.usuario import UsuarioRepositorio

__all__ = [
    "MensagemRepositorio",
    "MovimentoDeCaixaRepositorio",
    "NovidadeRepositorio",
    "ProdutoRepositorio",
    "RepositorioBase",
    "ServicoDaOficinaRepositorio",
    "UsuarioRepositorio",
]

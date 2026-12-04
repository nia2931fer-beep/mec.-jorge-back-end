"""Modelos de domínio: as entidades do sistema, com seus dados e suas regras.

Cada entidade é responsável por manter o próprio estado válido: o `Usuario`
normaliza o próprio e-mail e só aceita a senha em forma de hash.
"""

# Importar as entidades aqui registra as tabelas no SQLAlchemy (é o que
# `criar_tabelas()` usa) e permite escrever `from app.models import Usuario`.
from app.models.mensagem import Mensagem
from app.models.novidade import Novidade
from app.models.produto import Produto
from app.models.servico_da_oficina import ServicoDaOficina
from app.models.token_redefinicao_senha import TokenRedefinicaoSenha
from app.models.usuario import Usuario

__all__ = [
    "Mensagem",
    "Novidade",
    "Produto",
    "ServicoDaOficina",
    "TokenRedefinicaoSenha",
    "Usuario",
]

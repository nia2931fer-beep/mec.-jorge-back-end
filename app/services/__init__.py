"""Serviços de aplicação: onde as operações do sistema são orquestradas.

Um serviço recebe repositórios e colaboradores pelo construtor (injeção de
dependência), aplica as regras de negócio e levanta exceções de domínio. Ele
não conhece HTTP: não importa `fastapi`, não devolve códigos de status. O
mesmo serviço funcionaria em um programa de terminal.
"""

from app.services.autenticacao import AutenticacaoServico
from app.services.caixa import CaixaServico
from app.services.instagram import InstagramServico
from app.services.lembrete import LembreteServico, ResultadoDoEnvio
from app.services.mensagem import MensagemServico
from app.services.novidade import NovidadeServico
from app.services.produto import ProdutoServico
from app.services.servico_da_oficina import ServicoDaOficinaServico
from app.services.usuario import UsuarioServico

__all__ = [
    "AutenticacaoServico",
    "CaixaServico",
    "InstagramServico",
    "LembreteServico",
    "MensagemServico",
    "NovidadeServico",
    "ProdutoServico",
    "ResultadoDoEnvio",
    "ServicoDaOficinaServico",
    "UsuarioServico",
]

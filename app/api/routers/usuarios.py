"""Endpoints de usuário: cadastro.

A rota traduz HTTP em uma chamada de serviço e devolve o resultado. Não há
consulta ao banco, `if` de regra de negócio nem `raise HTTPException`: os erros
de negócio sobem como exceções de domínio e são convertidos em código de status
por `main.py`.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.dependencies import obter_usuario_logado, obter_usuario_servico
from app.models import Usuario
from app.schemas import PerfilUpdate, SenhaUpdate, UsuarioCreate, UsuarioOut
from app.services import UsuarioServico

router = APIRouter(prefix="/usuarios", tags=["Usuários"])


@router.post(
    "",
    response_model=UsuarioOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar usuário",
    responses={409: {"description": "E-mail já cadastrado"}},
)
def cadastrar_usuario(
    dados: UsuarioCreate,
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
) -> UsuarioOut:
    """Cadastra um novo usuário com a senha armazenada como hash."""
    return servico.cadastrar(dados.nome, dados.email, dados.senha)


# ------------------------------ Minha conta (Dia 11) ------------------------------
# Servem ADMINISTRADOR e CLIENTE: cada um só edita a PRÓPRIA conta, porque o usuário vem
# do cookie de sessão (obter_usuario_logado), nunca de um id enviado pelo front.
# Não existe "/usuarios/{id}": assim ninguém consegue editar a conta de outra pessoa.
RESPOSTAS_LOGADO = {401: {"description": "Sem login"}}


@router.put(
    "/me",
    response_model=UsuarioOut,
    summary="Editar minha conta (nome e e-mail)",
    responses={
        **RESPOSTAS_LOGADO,
        409: {"description": "E-mail já cadastrado"},
        422: {"description": "Dados inválidos ou senha atual incorreta"},
        429: {"description": "Muitas tentativas"},
    },
)
def editar_minha_conta(
    dados: PerfilUpdate,
    usuario: Annotated[Usuario, Depends(obter_usuario_logado)],
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
) -> UsuarioOut:
    """Altera só o que foi enviado. Trocar o e-mail exige `senhaAtual`."""
    return servico.atualizar_perfil(usuario, dados.nome, dados.email, dados.senha_atual)


@router.put(
    "/me/senha",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Trocar minha senha",
    responses={
        **RESPOSTAS_LOGADO,
        422: {"description": "Senha atual incorreta ou nova senha inválida"},
        429: {"description": "Muitas tentativas"},
    },
)
def trocar_minha_senha(
    dados: SenhaUpdate,
    usuario: Annotated[Usuario, Depends(obter_usuario_logado)],
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
) -> None:
    """Confere a senha atual e grava o hash da nova. Não devolve nada (204)."""
    servico.trocar_senha(usuario, dados.senha_atual, dados.senha_nova)

"""Endpoints de usuário: cadastro.

A rota traduz HTTP em uma chamada de serviço e devolve o resultado. Não há
consulta ao banco, `if` de regra de negócio nem `raise HTTPException`: os erros
de negócio sobem como exceções de domínio e são convertidos em código de status
por `main.py`.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.dependencies import (
    NOME_COOKIE_SESSAO,
    obter_emissor_de_token,
    obter_usuario_servico,
)
from app.core.config import obter_configuracao
from app.core.tokens import MINUTOS_SESSAO, EmissorDeToken
from app.schemas import UsuarioCreate, UsuarioOut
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
    response: Response,
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
    emissor: Annotated[EmissorDeToken, Depends(obter_emissor_de_token)],
) -> UsuarioOut:
    """Cadastra o usuário e inicia uma sessão válida por 120 minutos."""
    usuario = servico.cadastrar(dados.nome, dados.email, dados.senha)

    # Após o cadastro, o mesmo tipo de sessão usado no login é emitido.
    token = emissor.emitir(usuario.id)
    config = obter_configuracao()
    response.set_cookie(
        key=NOME_COOKIE_SESSAO,
        value=token,
        max_age=MINUTOS_SESSAO * 60,
        httponly=True,
        secure=config.cookie_seguro,
        samesite=config.politica_samesite,
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return usuario

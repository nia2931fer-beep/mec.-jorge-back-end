"""Endpoints de autenticação: login, logout e "quem sou eu".

O token de sessão viaja num cookie `httpOnly`: o JavaScript do site não consegue lê-lo
(então um script malicioso injetado na página não rouba o login). O navegador o envia
sozinho em cada requisição, desde que o front use `credentials: 'include'`.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.api.dependencies import (
    NOME_COOKIE_SESSAO,
    obter_autenticacao_servico,
    obter_usuario_logado,
)
from app.core.config import obter_configuracao
from app.core.tokens import MINUTOS_SESSAO
from app.models import Usuario
from app.schemas import LoginIn, UsuarioOut
from app.services import AutenticacaoServico

router = APIRouter(prefix="/auth", tags=["Autenticação"])


def _gravar_cookie(response: Response, token: str) -> None:
    """Coloca o token de sessão no cookie da resposta."""
    config = obter_configuracao()
    response.set_cookie(
        key=NOME_COOKIE_SESSAO,
        value=token,
        max_age=MINUTOS_SESSAO * 60,  # o navegador descarta o cookie após 120 minutos
        httponly=True,  # invisível para o JavaScript da página
        secure=config.cookie_seguro,  # true em produção: só viaja por HTTPS
        samesite=config.politica_samesite,
        path="/",
    )


def _apagar_cookie(response: Response) -> None:
    """Manda o navegador apagar o cookie (precisa repetir os mesmos atributos)."""
    config = obter_configuracao()
    response.delete_cookie(
        key=NOME_COOKIE_SESSAO,
        path="/",
        secure=config.cookie_seguro,
        httponly=True,
        samesite=config.politica_samesite,
    )


@router.post(
    "/login",
    response_model=UsuarioOut,
    summary="Entrar",
    responses={
        401: {"description": "E-mail ou senha incorretos"},
        429: {"description": "Muitas tentativas seguidas"},
    },
)
def entrar(
    dados: LoginIn,
    request: Request,
    response: Response,
    servico: Annotated[AutenticacaoServico, Depends(obter_autenticacao_servico)],
) -> UsuarioOut:
    """Confere e-mail e senha, grava o cookie de sessão e devolve o usuário."""
    # Endereço de quem está tentando (atrás de proxy, veja o LEIAME: --proxy-headers).
    origem = request.client.host if request.client else "desconhecida"
    usuario, token = servico.entrar(dados.email, dados.senha, origem)
    _gravar_cookie(response, token)
    response.headers["Cache-Control"] = "no-store"  # nada de login em cache
    return usuario


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Sair",
)
def sair(response: Response) -> None:
    """Apaga o cookie de sessão. Pode ser chamado mesmo sem estar logado."""
    _apagar_cookie(response)


@router.get(
    "/me",
    response_model=UsuarioOut,
    summary="Quem está logado",
    responses={401: {"description": "Sem login válido"}},
)
def quem_sou_eu(
    response: Response,
    usuario: Annotated[Usuario, Depends(obter_usuario_logado)],
) -> UsuarioOut:
    """Devolve o usuário da sessão atual. O front usa ao abrir o site para confirmar o login."""
    response.headers["Cache-Control"] = "no-store"
    return usuario

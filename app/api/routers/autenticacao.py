"""Endpoints de autenticação: login, logout e "quem sou eu".

O token de sessão viaja num cookie `httpOnly`: o JavaScript do site não consegue lê-lo
(então um script malicioso injetado na página não rouba o login). O navegador o envia
sozinho em cada requisição, desde que o front use `credentials: 'include'`.
"""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response, status

from app.api.dependencies import (
    NOME_COOKIE_SESSAO,
    obter_autenticacao_servico,
    obter_recuperacao_senha_servico,
    obter_usuario_logado,
)
from app.core.config import obter_configuracao
from app.models import Usuario
from app.schemas import (
    LoginIn,
    RedefinirSenhaIn,
    SolicitarRedefinicaoSenhaIn,
    UsuarioOut,
)
from app.services import AutenticacaoServico
from app.services.recuperacao_senha import RecuperacaoSenhaServico

router = APIRouter(prefix="/auth", tags=["Autenticação"])


def _gravar_cookie(response: Response, token: str) -> None:
    """Coloca o token de sessão no cookie da resposta."""
    config = obter_configuracao()
    response.set_cookie(
        key=NOME_COOKIE_SESSAO,
        value=token,
        max_age=config.token_horas * 3600,  # o navegador descarta o cookie quando o token vence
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
    "/forgot-password",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Solicitar redefinição de senha",
    responses={202: {"description": "Se a conta existir, será enviado um link."}, 429: {"description": "Muitas solicitações"}},
)
def solicitar_redefinicao(
    dados: SolicitarRedefinicaoSenhaIn,
    request: Request,
    response: Response,
    tarefas: BackgroundTasks,
    servico: Annotated[
        RecuperacaoSenhaServico, Depends(obter_recuperacao_senha_servico)
    ],
) -> dict[str, str]:
    """Responde igualmente para e-mails existentes e inexistentes."""
    origem = request.client.host if request.client else "desconhecida"
    email = servico.solicitar(str(dados.email), origem)
    if email is not None:
        tarefas.add_task(servico.enviar_email, *email)
    response.headers["Cache-Control"] = "no-store"
    return {
        "mensagem": (
            "Se houver uma conta com esse e-mail, enviaremos instruções para redefinir a senha."
        )
    }


@router.post(
    "/reset-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Confirmar nova senha",
    responses={400: {"description": "Token inválido ou expirado"}, 429: {"description": "Muitas tentativas"}},
)
def redefinir_senha(
    dados: RedefinirSenhaIn,
    request: Request,
    response: Response,
    servico: Annotated[
        RecuperacaoSenhaServico, Depends(obter_recuperacao_senha_servico)
    ],
) -> None:
    """Valida o token de uso único e grava a nova senha como hash."""
    origem = request.client.host if request.client else "desconhecida"
    servico.redefinir(dados.token, dados.senha_nova, origem)
    response.headers["Cache-Control"] = "no-store"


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

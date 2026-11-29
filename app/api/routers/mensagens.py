"""Endpoints das mensagens de contato.

- POST /mensagens           -> PÚBLICO: o formulário "Fale conosco" do site.
- GET/PATCH/DELETE ...      -> SÓ ADMIN: o painel que lê e administra as mensagens.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.api.dependencies import exigir_admin, obter_mensagem_servico
from app.models import Usuario
from app.schemas import (
    ContagemOut,
    MensagemCreate,
    MensagemOut,
    MensagemRecebida,
    PaginaDeMensagens,
)
from app.services import MensagemServico

router = APIRouter(prefix="/mensagens", tags=["Mensagens de contato"])

# Dados pessoais (nome, telefone) não devem ficar guardados em cache do navegador.
SEM_CACHE = {"Cache-Control": "no-store"}


@router.post(
    "",
    response_model=MensagemRecebida,
    status_code=status.HTTP_201_CREATED,
    summary="Enviar mensagem de contato (público)",
    responses={
        422: {"description": "Dados inválidos"},
        429: {"description": "Muitos envios em pouco tempo"},
    },
)
def enviar_mensagem(
    dados: MensagemCreate,
    request: Request,
    servico: MensagemServico = Depends(obter_mensagem_servico),
) -> MensagemRecebida:
    """Recebe o formulário de contato. Não exige login."""
    origem = request.client.host if request.client else "desconhecida"
    servico.enviar(
        dados.nome,
        dados.telefone,
        dados.texto,
        origem,
        dados.website,
        email=dados.email,
        servico=dados.servico,
        aceita_lembretes=dados.aceita_lembretes,
    )
    # Resposta igual para mensagem gravada e para robô descartado.
    return MensagemRecebida()


@router.get(
    "",
    response_model=PaginaDeMensagens,
    summary="Listar mensagens (admin)",
    responses={401: {"description": "Sem login"}, 403: {"description": "Não é administrador"}},
)
def listar_mensagens(
    response: Response,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: MensagemServico = Depends(obter_mensagem_servico),
    lida: Annotated[bool | None, Query(description="true = só lidas; false = só não lidas")] = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    por_pagina: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginaDeMensagens:
    """Lista as mensagens, das mais novas para as mais antigas."""
    response.headers.update(SEM_CACHE)
    mensagens, total = servico.listar(lida=lida, pagina=pagina, por_pagina=por_pagina)
    return PaginaDeMensagens(
        itens=[MensagemOut.model_validate(m) for m in mensagens],
        total=total,
        pagina=pagina,
        por_pagina=por_pagina,
    )


# ATENÇÃO À ORDEM: "/nao-lidas" vem ANTES de "/{mensagem_id}". Se fosse depois, o
# FastAPI tentaria ler "nao-lidas" como um id inteiro e responderia 422.
@router.get(
    "/nao-lidas",
    response_model=ContagemOut,
    summary="Contar mensagens não lidas (admin)",
)
def contar_nao_lidas(
    response: Response,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: MensagemServico = Depends(obter_mensagem_servico),
) -> ContagemOut:
    """O número do selo vermelho do painel."""
    response.headers.update(SEM_CACHE)
    return ContagemOut(total=servico.contar_nao_lidas())


@router.patch(
    "/{mensagem_id}/lida",
    response_model=MensagemOut,
    summary="Marcar mensagem como lida (admin)",
    responses={404: {"description": "Mensagem não encontrada"}},
)
def marcar_como_lida(
    mensagem_id: int,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: MensagemServico = Depends(obter_mensagem_servico),
) -> MensagemOut:
    """Marca a mensagem como lida e devolve a mensagem atualizada."""
    return MensagemOut.model_validate(servico.marcar_como_lida(mensagem_id))


@router.delete(
    "/{mensagem_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Apagar mensagem (admin)",
    responses={404: {"description": "Mensagem não encontrada"}},
)
def apagar_mensagem(
    mensagem_id: int,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: MensagemServico = Depends(obter_mensagem_servico),
) -> None:
    """Apaga a mensagem de vez."""
    servico.apagar(mensagem_id)

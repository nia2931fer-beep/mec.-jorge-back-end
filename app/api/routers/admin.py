"""Endpoints da área administrativa.

Por enquanto só existe um endpoint de verificação. Todo endpoint novo do painel
(produtos, mensagens...) deve declarar `Depends(exigir_admin)`.
"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import exigir_admin
from app.models import Usuario

router = APIRouter(prefix="/admin", tags=["Administração"])


@router.get(
    "/status",
    summary="Verificar acesso de administrador",
    responses={
        401: {"description": "Sem login"},
        403: {"description": "Logado, mas não é administrador"},
    },
)
def status_admin(usuario: Annotated[Usuario, Depends(exigir_admin)]) -> dict[str, str]:
    """Responde 200 só para administrador logado."""
    return {"mensagem": "Área administrativa", "usuario": usuario.nome}

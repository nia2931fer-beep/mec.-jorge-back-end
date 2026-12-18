"""Endpoint do carrossel do Instagram.

  GET /instagram/posts   PÚBLICO  últimos posts do Instagram da oficina

Sempre responde 200: se o Instagram estiver fora do ar ou sem token, a lista vem
vazia e o site esconde o carrossel. O token NUNCA sai da API.
"""

from fastapi import APIRouter, Depends, Response

from app.api.dependencies import obter_instagram_servico
from app.schemas.instagram import InstagramOut, PostOut
from app.services import InstagramServico

router = APIRouter(prefix="/instagram", tags=["Instagram"])


@router.get("/posts", response_model=InstagramOut, summary="Últimos posts do Instagram (público)")
def listar_posts(
    resposta: Response,
    servico: InstagramServico = Depends(obter_instagram_servico),
) -> InstagramOut:
    """Dados do carrossel da página Sobre. O navegador pode guardar por 5 minutos."""
    resposta.headers["Cache-Control"] = "public, max-age=300"
    resultado = servico.obter()
    return InstagramOut(
        posts=[PostOut.model_validate(p) for p in resultado.posts],
        perfil_url=resultado.perfil_url,
        configurado=resultado.configurado,
    )

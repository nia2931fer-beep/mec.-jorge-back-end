"""Contrato JSON do carrossel do Instagram (GET /instagram/posts)."""

from __future__ import annotations

from typing import Literal

from app.schemas.base import DataHoraUTC, EsquemaDeSaida


class PostOut(EsquemaDeSaida):
    """Um post do carrossel."""

    id: str
    tipo: Literal["imagem", "video", "album"]
    imagem: str
    link: str
    legenda: str
    publicado_em: DataHoraUTC | None


class InstagramOut(EsquemaDeSaida):
    """Resposta da rota. `configurado=false` = ainda não há token: o site mostra só o botão do perfil."""

    posts: list[PostOut]
    perfil_url: str
    configurado: bool

"""Conversa com a API do Instagram e transforma a resposta em posts prontos para o site.

Duas partes bem separadas:
  1. `normalizar_posts`  -> função PURA: recebe o JSON do Instagram e devolve a lista
     limpa. Não usa internet, então é fácil de testar.
  2. `BuscadorNaApi`    -> faz a chamada HTTP de verdade (só com a biblioteca padrão,
     sem instalar nada novo).

O serviço (app/services/instagram.py) recebe o buscador por injeção: nos testes
trocamos por um falso e nenhum teste precisa da internet.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.core.exceptions import InstagramIndisponivel

URL_BASE = "https://graph.instagram.com"
# Só pedimos ao Instagram o que o carrossel usa.
CAMPOS = "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp"
TEMPO_LIMITE_SEGUNDOS = 6
TAMANHO_MAXIMO_LEGENDA = 140


@dataclass(frozen=True)
class Post:
    """Um post do Instagram, já pronto para o site."""

    id: str
    tipo: str            # "imagem", "video" ou "album"
    imagem: str          # foto do post (no vídeo, é a capa)
    link: str            # endereço do post no Instagram
    legenda: str         # texto curto, sem quebras de linha
    publicado_em: datetime | None


# Como o Instagram chama cada tipo -> como nós chamamos.
TIPOS = {"IMAGE": "imagem", "VIDEO": "video", "CAROUSEL_ALBUM": "album"}


def _encurtar(texto: str) -> str:
    """Tira quebras de linha e corta a legenda no tamanho máximo, com reticências."""
    limpo = " ".join((texto or "").split())
    if len(limpo) <= TAMANHO_MAXIMO_LEGENDA:
        return limpo
    return limpo[: TAMANHO_MAXIMO_LEGENDA - 1].rstrip() + "…"


def _ler_data(texto: str | None) -> datetime | None:
    """Lê a data do Instagram (ex.: 2026-12-01T14:30:00+0000). Se vier estranha, devolve None."""
    if not texto:
        return None
    try:
        return datetime.strptime(texto, "%Y-%m-%dT%H:%M:%S%z")
    except ValueError:
        return None


def normalizar_posts(resposta: Any) -> list[Post]:
    """Converte o JSON do Instagram em posts. Ignora o que não der para mostrar.

    Regras:
      - vídeo usa a CAPA (thumbnail_url); foto e álbum usam media_url;
      - post sem imagem ou sem link é descartado (o carrossel não mostraria nada);
      - tipo desconhecido (ex.: um formato novo do Instagram) é descartado;
      - a ordem do Instagram é mantida (mais novo primeiro).
    """
    if not isinstance(resposta, dict) or not isinstance(resposta.get("data"), list):
        raise InstagramIndisponivel("Resposta inesperada do Instagram.")

    posts: list[Post] = []
    for item in resposta["data"]:
        if not isinstance(item, dict):
            continue
        tipo = TIPOS.get(item.get("media_type", ""))
        if tipo is None:
            continue
        imagem = item.get("thumbnail_url") if tipo == "video" else item.get("media_url")
        link = item.get("permalink")
        if not imagem or not link or not item.get("id"):
            continue
        posts.append(
            Post(
                id=str(item["id"]),
                tipo=tipo,
                imagem=imagem,
                link=link,
                legenda=_encurtar(item.get("caption", "")),
                publicado_em=_ler_data(item.get("timestamp")),
            )
        )
    return posts


class BuscadorNaApi:
    """Pergunta ao Instagram quais são os últimos posts da conta dona do token."""

    def __init__(self, token: str, quantidade: int, abrir: Callable[..., Any] = urlopen) -> None:
        self._token = token
        self._quantidade = quantidade
        self._abrir = abrir  # trocável nos testes

    def buscar(self) -> list[Post]:
        parametros = urlencode({"fields": CAMPOS, "limit": self._quantidade, "access_token": self._token})
        pedido = Request(f"{URL_BASE}/me/media?{parametros}", headers={"Accept": "application/json"})
        try:
            with self._abrir(pedido, timeout=TEMPO_LIMITE_SEGUNDOS) as resposta:
                corpo = json.loads(resposta.read().decode("utf-8"))
        except HTTPError as erro:
            # 400/401/403 costuma ser token vencido ou revogado. NUNCA colocamos o token na mensagem.
            raise InstagramIndisponivel(f"O Instagram recusou o pedido (HTTP {erro.code}).") from None
        except (URLError, TimeoutError, OSError):
            raise InstagramIndisponivel("Não foi possível falar com o Instagram.") from None
        except (ValueError, UnicodeDecodeError):
            raise InstagramIndisponivel("O Instagram respondeu algo que não é JSON.") from None
        return normalizar_posts(corpo)


def renovar_token(token: str, abrir: Callable[..., Any] = urlopen) -> tuple[str, int]:
    """Troca o token por um novo, válido por mais 60 dias. Devolve (token_novo, segundos_de_validade).

    Regra da Meta: o token precisa ter pelo menos 24 horas de vida e ainda não ter vencido.
    Token vencido não renova: é preciso gerar outro no painel da Meta.
    """
    parametros = urlencode({"grant_type": "ig_refresh_token", "access_token": token})
    try:
        with abrir(f"{URL_BASE}/refresh_access_token?{parametros}", timeout=TEMPO_LIMITE_SEGUNDOS) as resposta:
            corpo = json.loads(resposta.read().decode("utf-8"))
    except HTTPError as erro:
        raise InstagramIndisponivel(
            f"O Instagram recusou a renovação (HTTP {erro.code}). Token vencido? Gere outro no painel da Meta."
        ) from None
    except (URLError, TimeoutError, OSError):
        raise InstagramIndisponivel("Não foi possível falar com o Instagram.") from None
    except (ValueError, UnicodeDecodeError):
        raise InstagramIndisponivel("O Instagram respondeu algo que não é JSON.") from None
    novo = corpo.get("access_token") if isinstance(corpo, dict) else None
    validade = corpo.get("expires_in") if isinstance(corpo, dict) else None
    if not novo or not isinstance(validade, int):
        raise InstagramIndisponivel("Resposta inesperada do Instagram na renovação.")
    return novo, validade

"""Serviço do carrossel do Instagram.

Responsabilidades:
  - decidir SE há como buscar (token configurado);
  - guardar o resultado em CACHE por alguns minutos (o Instagram limita as chamadas e
    cada visitante do site não deve gerar uma chamada nova);
  - se o Instagram falhar, continuar mostrando o último resultado bom ("stale-if-error");
  - nunca derrubar a página: o carrossel é um enfeite, não pode quebrar o site.

Sem HTTP aqui: o serviço recebe o `buscador` (qualquer objeto com `.buscar()`) e um
`relogio`, ambos trocáveis nos testes.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from typing import Callable, Protocol

from app.core.exceptions import InstagramIndisponivel
from app.core.instagram import Post

registro = logging.getLogger(__name__)


class Buscador(Protocol):
    def buscar(self) -> list[Post]: ...


@dataclass(frozen=True)
class Resultado:
    """O que o site recebe."""

    posts: list[Post]
    perfil_url: str
    configurado: bool  # False = não há token: o site esconde o carrossel


class InstagramServico:
    def __init__(
        self,
        buscador: Buscador | None,
        perfil_url: str,
        cache_segundos: int,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self._buscador = buscador
        self._perfil_url = perfil_url
        self._cache_segundos = cache_segundos
        self._relogio = relogio
        self._posts: list[Post] = []
        self._guardado_em: float | None = None
        # Dois visitantes chegando juntos não devem disparar duas chamadas ao Instagram.
        self._trava = threading.Lock()

    def obter(self) -> Resultado:
        if self._buscador is None:
            return Resultado([], self._perfil_url, configurado=False)

        with self._trava:
            if self._cache_valido():
                return Resultado(list(self._posts), self._perfil_url, True)
            try:
                self._posts = self._buscador.buscar()
            except InstagramIndisponivel as erro:
                # Registramos o motivo (para VOCÊ ver no log do Render), mas o visitante
                # recebe o que já tínhamos guardado (ou lista vazia, se nunca deu certo).
                registro.warning("Instagram indisponível: %s", erro)
                # Espera um pouco antes de tentar de novo, para não martelar um Instagram fora do ar.
                self._guardado_em = self._relogio() - self._cache_segundos + min(60, self._cache_segundos)
                return Resultado(list(self._posts), self._perfil_url, True)
            self._guardado_em = self._relogio()
            return Resultado(list(self._posts), self._perfil_url, True)

    def _cache_valido(self) -> bool:
        return self._guardado_em is not None and (self._relogio() - self._guardado_em) < self._cache_segundos

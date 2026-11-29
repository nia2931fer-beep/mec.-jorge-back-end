"""Limite de tentativas de login (proteção contra adivinhar senha por força bruta).

LIMITAÇÃO CONHECIDA: o controle fica na memória deste processo. Serve para uma API
com UM processo (o caso do Render gratuito). Se um dia houver vários processos ou
servidores, o contador precisa ir para um lugar compartilhado (ex.: Redis).
"""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable
from threading import Lock

from app.core.exceptions import ErroDeDominio, MuitasTentativas

# Acima deste número de chaves guardadas, varre e descarta as vencidas (evita a
# memória crescer sem limite se alguém gerar milhares de e-mails falsos).
LIMITE_DE_CHAVES = 10_000


class LimitadorDeTentativas:
    """Conta falhas recentes por chave (ex.: um e-mail, ou o endereço de quem tenta)."""

    def __init__(
        self,
        janela_segundos: int = 900,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self._janela = janela_segundos
        self._relogio = relogio  # injetável: os testes usam um relógio falso
        self._falhas: dict[str, deque[float]] = {}
        self._trava = Lock()  # a API atende várias requisições ao mesmo tempo

    def _falhas_recentes(self, chave: str) -> deque[float] | None:
        """Descarta as falhas fora da janela e devolve as que restam (use com a trava)."""
        falhas = self._falhas.get(chave)
        if falhas is None:
            return None
        limite = self._relogio() - self._janela
        while falhas and falhas[0] <= limite:
            falhas.popleft()
        if not falhas:
            del self._falhas[chave]
            return None
        return falhas

    def verificar(
        self, chave: str, maximo: int, erro: type[ErroDeDominio] = MuitasTentativas
    ) -> None:
        """Levanta `erro` se a chave já acumulou `maximo` ocorrências na janela.

        O `erro` padrão é o do login (MuitasTentativas). Outras partes do sistema
        passam o seu, com mensagem própria (ex.: MuitosEnvios, no contato).
        """
        with self._trava:
            falhas = self._falhas_recentes(chave)
            if falhas is not None and len(falhas) >= maximo:
                raise erro()

    def registrar_falha(self, chave: str) -> None:
        """Anota uma ocorrência agora (no login, uma falha; no contato, um envio)."""
        with self._trava:
            self._falhas_recentes(chave)
            self._falhas.setdefault(chave, deque()).append(self._relogio())
            if len(self._falhas) > LIMITE_DE_CHAVES:
                for outra in list(self._falhas):
                    self._falhas_recentes(outra)

    def limpar(self, chave: str) -> None:
        """Zera a contagem da chave (chamado quando o login dá certo)."""
        with self._trava:
            self._falhas.pop(chave, None)

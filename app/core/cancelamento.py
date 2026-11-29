"""Token do link "cancelar lembretes" que vai em cada e-mail.

O link não pode exigir login (o cliente nem tem conta), mas também não pode ser
adivinhável: senão qualquer pessoa cancelaria o lembrete dos outros. A solução é
assinar o e-mail com a SECRET_KEY: só quem tem a chave consegue fabricar um link
válido, e o link só serve para cancelar (não é um token de login).
"""

from __future__ import annotations

from datetime import timedelta

import jwt

from app.core.datas import agora_utc
from app.core.tokens import ALGORITMO

# Marca que identifica este tipo de token. Um token de login não tem essa marca e
# por isso nunca cancela nada; e este token nunca serve como login.
FINALIDADE = "cancelar_lembretes"

# O link vai num e-mail que pode ser aberto meses depois: validade longa (1 ano).
VALIDADE_EM_DIAS = 365


class TokenDeCancelamento:
    """Emite e valida o token de cancelamento de lembretes."""

    def __init__(self, chave: str, dias: int = VALIDADE_EM_DIAS) -> None:
        self._chave = chave
        self._dias = dias

    def emitir(self, email: str) -> str:
        """Cria o token para o e-mail informado."""
        agora = agora_utc()
        carga = {
            "sub": email,
            "fin": FINALIDADE,
            "iat": agora,
            "exp": agora + timedelta(days=self._dias),
        }
        return jwt.encode(carga, self._chave, algorithm=ALGORITMO)

    def validar(self, token: str) -> str | None:
        """Devolve o e-mail se o token é legítimo e não venceu; senão, `None`."""
        try:
            dados = jwt.decode(
                token,
                self._chave,
                algorithms=[ALGORITMO],
                options={"require": ["exp", "iat", "sub", "fin"]},
            )
        except jwt.PyJWTError:
            return None
        if dados.get("fin") != FINALIDADE or not isinstance(dados.get("sub"), str):
            return None
        return dados["sub"]

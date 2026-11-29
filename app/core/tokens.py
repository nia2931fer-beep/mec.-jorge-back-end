"""Token de sessão (JWT): emissão e validação.

Como no hash de senha, o resto do sistema depende do CONTRATO `EmissorDeToken`,
não da biblioteca JWT. Nos testes, outro emissor pode entrar no lugar.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import timedelta

import jwt

from app.core.datas import agora_utc

# Algoritmo fixo na hora de VALIDAR: nunca aceitamos o algoritmo que o próprio token
# declara (ataque clássico: token com "alg: none", sem assinatura nenhuma).
ALGORITMO = "HS256"

# Sessão de acesso: o token e o cookie vencem juntos após 120 minutos.
# Mantemos o prazo em minutos para evitar ambiguidades entre horas e minutos.
MINUTOS_SESSAO = 120


class EmissorDeToken(ABC):
    """Contrato de emissão e validação do token de sessão."""

    @abstractmethod
    def emitir(self, usuario_id: int) -> str:
        """Cria um token de sessão para o usuário."""

    @abstractmethod
    def validar(self, token: str) -> int | None:
        """Devolve o id do usuário se o token é legítimo e não venceu; senão, `None`."""


class TokenJWT(EmissorDeToken):
    """Implementação com JWT assinado (HS256)."""

    def __init__(self, chave: str, horas: int) -> None:
        self._chave = chave
        self._horas = horas

    def emitir(self, usuario_id: int) -> str:
        agora = agora_utc()
        carga = {
            "sub": str(usuario_id),  # "sub" (subject) = de quem é o token; o JWT exige texto
            "iat": agora,  # emitido em
            "exp": agora + timedelta(hours=self._horas),  # vence em
        }
        return jwt.encode(carga, self._chave, algorithm=ALGORITMO)

    def validar(self, token: str) -> int | None:
        try:
            dados = jwt.decode(
                token,
                self._chave,
                algorithms=[ALGORITMO],
                options={"require": ["exp", "iat", "sub"]},
            )
            return int(dados["sub"])
        except (jwt.PyJWTError, ValueError, KeyError, TypeError):
            # Assinatura errada, token vencido, lixo, campo faltando... tudo vira
            # "não vale". Quem chama não precisa saber o motivo.
            return None

"""Segurança: funções de hash de senha e verificação de hash.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from functools import lru_cache

import bcrypt

# O bcrypt só considera os primeiros 72 BYTES da senha (e a versão 5 recusa
# senhas maiores). Em UTF-8 um caractere acentuado ocupa 2 bytes, então o limite
# é conferido em bytes, não em caracteres — ver `schemas.UsuarioCreate`.
LIMITE_BYTES_SENHA = 72


class HashDeSenha(ABC):
    """Contrato de implementação de hash de senha. A aplicação só usa a interface, não
    [o resto desta docstring está cortado no print do manual]
    """

    @abstractmethod
    def gerar(self, senha: str) -> str:
        """Devolve o hash da senha informada."""

    @abstractmethod
    def verificar(self, senha: str, hash_armazenado: str) -> bool:
        """Confere se a senha corresponde ao hash gravado."""


class HashBcrypt(HashDeSenha):
    """Implementação de hash de senha usando o algoritmo bcrypt.
    """

    def gerar(self, senha: str) -> str:
        return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("ascii")

    def verificar(self, senha: str, hash_armazenado: str) -> bool:
        senha_bytes = senha.encode("utf-8")
        if len(senha_bytes) > LIMITE_BYTES_SENHA:
            # Nenhuma senha cadastrada passa desse tamanho; responder "não confere"
            # é mais seguro do que deixar o bcrypt lançar um erro inesperado.
            return False
        return bcrypt.checkpw(senha_bytes, hash_armazenado.encode("ascii"))


@lru_cache
def hash_falso() -> str:
    """Hash bcrypt de uma senha que ninguém usa, calculado uma única vez.

    No login, quando o e-mail NÃO existe, conferimos a senha contra este hash só
    para gastar o mesmo tempo de um login de verdade. Sem isso, "e-mail inexistente"
    responderia mais rápido que "senha errada", e um atacante mediria a diferença
    para descobrir quais e-mails têm conta.
    """
    return HashBcrypt().gerar("senha-que-ninguem-usa")

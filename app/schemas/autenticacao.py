"""Contrato JSON do login."""

from pydantic import EmailStr, Field, field_validator

from app.core.security import LIMITE_BYTES_SENHA
from app.schemas.base import EsquemaDeEntrada


class LoginIn(EsquemaDeEntrada):
    """Dados recebidos no login.

    Sem regra de tamanho mínimo na senha de propósito: o login só confere o que
    foi cadastrado. O limite máximo evita receber textos enormes.
    """

    email: EmailStr
    senha: str = Field(min_length=1, max_length=200)


class SolicitarRedefinicaoSenhaIn(EsquemaDeEntrada):
    """E-mail para enviar um link de redefinição."""

    email: EmailStr


class RedefinirSenhaIn(EsquemaDeEntrada):
    """Token do e-mail e nova senha."""

    token: str = Field(min_length=20, max_length=200)
    senha_nova: str = Field(min_length=6)

    @field_validator("senha_nova")
    @classmethod
    def _senha_cabe_no_bcrypt(cls, senha: str) -> str:
        if len(senha.encode("utf-8")) > LIMITE_BYTES_SENHA:
            raise ValueError(f"A senha pode ter no máximo {LIMITE_BYTES_SENHA} bytes.")
        return senha

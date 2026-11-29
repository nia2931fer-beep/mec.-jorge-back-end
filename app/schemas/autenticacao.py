"""Contrato JSON do login."""

from pydantic import EmailStr, Field

from app.schemas.base import EsquemaDeEntrada


class LoginIn(EsquemaDeEntrada):
    """Dados recebidos no login.

    Sem regra de tamanho mínimo na senha de propósito: o login só confere o que
    foi cadastrado. O limite máximo evita receber textos enormes.
    """

    email: EmailStr
    senha: str = Field(min_length=1, max_length=200)

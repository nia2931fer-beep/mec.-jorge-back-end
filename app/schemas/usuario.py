"""Contrato JSON de usuário."""

from pydantic import EmailStr, Field, field_validator

from app.core.security import LIMITE_BYTES_SENHA
from app.schemas.base import DataHoraUTC, EsquemaDeEntrada, EsquemaDeSaida


class UsuarioCreate(EsquemaDeEntrada):
    """Dados recebidos no cadastro de usuário."""

    nome: str = Field(min_length=1, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=6)

    @field_validator("senha")
    @classmethod
    def _senha_cabe_no_bcrypt(cls, senha: str) -> str:
        """O bcrypt só aceita até 72 bytes — conferido em BYTES, não letras."""
        if len(senha.encode("utf-8")) > LIMITE_BYTES_SENHA:
            raise ValueError(f"A senha pode ter no máximo {LIMITE_BYTES_SENHA} bytes.")
        return senha


def _senha_cabe(senha: str) -> str:
    """O bcrypt só aceita até 72 bytes (conferido em BYTES, não em letras)."""
    if len(senha.encode("utf-8")) > LIMITE_BYTES_SENHA:
        raise ValueError(f"A senha pode ter no máximo {LIMITE_BYTES_SENHA} bytes.")
    return senha


class PerfilUpdate(EsquemaDeEntrada):
    """Dados para editar a PRÓPRIA conta. Tudo é opcional: só o que for enviado muda.

    Não existe campo `papel` de propósito: ninguém vira administrador editando a conta.
    Se alguém enviar `papel` no JSON, ele é simplesmente ignorado.
    """

    nome: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    # Obrigatória só quando o e-mail muda (o serviço confere).
    senha_atual: str | None = Field(default=None, max_length=200)

    @field_validator("nome", mode="before")
    @classmethod
    def _tirar_espacos(cls, valor):
        return valor.strip() if isinstance(valor, str) else valor


class SenhaUpdate(EsquemaDeEntrada):
    """Dados para trocar a senha: a atual (para provar que é a própria pessoa) e a nova."""

    senha_atual: str = Field(min_length=1, max_length=200)
    senha_nova: str = Field(min_length=6)

    @field_validator("senha_nova")
    @classmethod
    def _senha_nova_cabe(cls, senha: str) -> str:
        return _senha_cabe(senha)


class UsuarioOut(EsquemaDeSaida):
    """Dados devolvidos sobre um usuário.

    Não declara a senha nem o hash — é o schema de saída que garante que eles
    nunca saiam da API, independentemente do que exista no modelo.
    """

    id: int
    nome: str
    email: EmailStr
    papel: str
    criado_em: DataHoraUTC

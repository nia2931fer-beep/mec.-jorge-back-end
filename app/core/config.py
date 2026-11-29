"""Configuração da aplicação, a partir de variáveis de ambiente.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

# Tamanho mínimo da chave que assina o token de login (32 caracteres = 256 bits).
TAMANHO_MINIMO_CHAVE = 32
POLITICAS_SAMESITE = ("lax", "strict", "none")


class ConfiguracaoInvalida(RuntimeError):
    """Falta (ou está errada) uma variável de ambiente obrigatória."""


def _ler_inteiro(nome: str, padrao: int) -> int:
    """Lê uma variável de ambiente como número inteiro."""
    bruto = os.getenv(nome, str(padrao)).strip()
    try:
        return int(bruto)
    except ValueError:
        raise ConfiguracaoInvalida(f"{nome} precisa ser um número inteiro (valor: {bruto!r}).") from None


def _ler_verdadeiro(nome: str, padrao: bool = False) -> bool:
    """Lê uma variável de ambiente como verdadeiro/falso (true, 1, sim)."""
    bruto = os.getenv(nome, "true" if padrao else "false").strip().lower()
    return bruto in ("1", "true", "sim", "yes")


@dataclass(frozen=True)
class Configuracao:
    """Parâmetros de execução da aplicação."""

    database_url: str = ""
    secret_key: str = ""
    token_horas: int = 8
    origens_permitidas: tuple[str, ...] = ()
    cookie_seguro: bool = False
    cookie_samesite: str = "lax"

    @classmethod
    def do_ambiente(cls) -> Configuracao:
        """Monta a configuração a partir das variáveis de ambiente."""
        origens = tuple(
            origem.strip().rstrip("/")
            for origem in os.getenv("ORIGENS_PERMITIDAS", "").split(",")
            if origem.strip()
        )
        return cls(
            database_url=os.getenv("DATABASE_URL", "").strip(),
            secret_key=os.getenv("SECRET_KEY", "").strip(),
            token_horas=_ler_inteiro("TOKEN_HORAS", 8),
            origens_permitidas=origens,
            cookie_seguro=_ler_verdadeiro("COOKIE_SEGURO"),
            cookie_samesite=os.getenv("COOKIE_SAMESITE", "lax").strip().lower(),
        )

    @property
    def url_banco(self) -> str:
        """Devolve a URL do banco de dados, ou levanta ConfiguracaoInvalida."""
        if not self.database_url:
            raise ConfiguracaoInvalida(
                "DATABASE_URL não definida. Copie o arquivo .env.example para .env "
                "e deixe ativo um dos dois caminhos: SQLite (local) ou PostgreSQL no Render."
            )
        return self.database_url

    @property
    def chave_secreta(self) -> str:
        """Devolve a chave do token de login, ou levanta ConfiguracaoInvalida."""
        if len(self.secret_key) < TAMANHO_MINIMO_CHAVE:
            raise ConfiguracaoInvalida(
                f"SECRET_KEY ausente ou curta demais (mínimo {TAMANHO_MINIMO_CHAVE} caracteres). "
                'Gere uma com: python -c "import secrets; print(secrets.token_urlsafe(48))" '
                "e cole no .env."
            )
        return self.secret_key

    @property
    def origens(self) -> tuple[str, ...]:
        """Devolve os endereços do site autorizados (CORS), ou levanta ConfiguracaoInvalida."""
        if not self.origens_permitidas:
            raise ConfiguracaoInvalida(
                "ORIGENS_PERMITIDAS não definida. Informe o endereço do site, "
                "por exemplo: http://localhost:5173"
            )
        if "*" in self.origens_permitidas:
            raise ConfiguracaoInvalida(
                "ORIGENS_PERMITIDAS não pode ser '*': com login por cookie, "
                "é preciso listar os endereços do site um a um."
            )
        return self.origens_permitidas

    @property
    def politica_samesite(self) -> str:
        """Devolve a política SameSite do cookie, ou levanta ConfiguracaoInvalida."""
        if self.cookie_samesite not in POLITICAS_SAMESITE:
            raise ConfiguracaoInvalida(
                f"COOKIE_SAMESITE inválido ({self.cookie_samesite!r}). Use: lax, strict ou none."
            )
        if self.cookie_samesite == "none" and not self.cookie_seguro:
            raise ConfiguracaoInvalida(
                "COOKIE_SAMESITE=none exige COOKIE_SEGURO=true (o navegador recusa o cookie sem HTTPS)."
            )
        return self.cookie_samesite

    def validar(self) -> None:
        """Confere tudo de uma vez, na subida da API: melhor falhar logo do que no primeiro login."""
        _ = (self.url_banco, self.chave_secreta, self.origens, self.politica_samesite)
        if not 1 <= self.token_horas <= 168:
            raise ConfiguracaoInvalida("TOKEN_HORAS precisa estar entre 1 e 168.")


@lru_cache
def obter_configuracao() -> Configuracao:
    """Devolve a configuração da aplicação, carregada uma única vez."""
    return Configuracao.do_ambiente()

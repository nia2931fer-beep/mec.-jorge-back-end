"""Configuração da aplicação, a partir de variáveis de ambiente.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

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
    secret_key: str = field(default="", repr=False)
    token_horas: int = 8
    origens_permitidas: tuple[str, ...] = ()
    cookie_seguro: bool = False
    cookie_samesite: str = "lax"
    # E-mail dos lembretes (Dia 6). SMTP_HOST vazio = e-mails só aparecem no terminal.
    smtp_host: str = ""
    smtp_porta: int = 587
    smtp_usuario: str = ""
    smtp_senha: str = field(default="", repr=False)
    email_remetente: str = ""
    resend_api_key: str = field(default="", repr=False)
    redefinicao_expira_minutos: int = 30
    site_url: str = "http://localhost:5173"
    frontend_url: str = "http://localhost:5173"
    # Produtos (Dia 7). Endereço público DESTA API: vai na URL completa das fotos.
    api_base_url: str = "http://localhost:8000"
    # Pasta onde ficam as fotos (a subpasta "products" é criada dentro dela).
    uploads_dir: str = "uploads"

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
            smtp_host=os.getenv("SMTP_HOST", "").strip(),
            smtp_porta=_ler_inteiro("SMTP_PORTA", 587),
            smtp_usuario=os.getenv("SMTP_USUARIO", "").strip(),
            smtp_senha=os.getenv("SMTP_SENHA", ""),
            email_remetente=os.getenv("EMAIL_REMETENTE", "").strip(),
            resend_api_key=os.getenv("RESEND_API_KEY", "").strip(),
            redefinicao_expira_minutos=_ler_inteiro("REDEFINICAO_EXPIRA_MINUTOS", 30),
            site_url=os.getenv("SITE_URL", "http://localhost:5173").strip().rstrip("/"),
            frontend_url=os.getenv(
                "FRONTEND_URL", os.getenv("SITE_URL", "http://localhost:5173")
            ).strip().rstrip("/"),
            api_base_url=os.getenv("API_BASE_URL", "http://localhost:8000").strip().rstrip("/"),
            uploads_dir=os.getenv("UPLOADS_DIR", "uploads").strip() or "uploads",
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

    @property
    def url_do_site(self) -> str:
        """Endereço público do site (vai nos links dos e-mails), ou levanta ConfiguracaoInvalida."""
        if not self.site_url.startswith(("http://", "https://")):
            raise ConfiguracaoInvalida(
                "SITE_URL precisa começar com http:// ou https:// (ex.: https://mecanicojorge.com.br)."
            )
        return self.site_url

    @property
    def url_do_frontend(self) -> str:
        """URL pública usada nos links para redefinir a senha."""
        if not self.frontend_url.startswith(("http://", "https://")):
            raise ConfiguracaoInvalida(
                "FRONTEND_URL precisa começar com http:// ou https://."
            )
        return self.frontend_url

    @property
    def url_da_api(self) -> str:
        """Endereço público desta API (vai na URL das fotos), ou levanta ConfiguracaoInvalida."""
        if not self.api_base_url.startswith(("http://", "https://")):
            raise ConfiguracaoInvalida(
                "API_BASE_URL precisa começar com http:// ou https:// (ex.: https://api-mecanico.onrender.com)."
            )
        return self.api_base_url

    @property
    def pasta_de_uploads(self) -> Path:
        """Pasta das fotos enviadas, como caminho do sistema de arquivos."""
        return Path(self.uploads_dir)

    def validar(self) -> None:
        """Confere tudo de uma vez, na subida da API: melhor falhar logo do que no primeiro login."""
        _ = (
            self.url_banco,
            self.chave_secreta,
            self.origens,
            self.politica_samesite,
            self.url_do_site,
            self.url_do_frontend,
            self.url_da_api,
        )
        if self.smtp_host and not 1 <= self.smtp_porta <= 65535:
            raise ConfiguracaoInvalida("SMTP_PORTA precisa estar entre 1 e 65535.")
        if self.smtp_host and not (self.email_remetente or self.smtp_usuario):
            raise ConfiguracaoInvalida("Com SMTP_HOST definido, informe EMAIL_REMETENTE (ou SMTP_USUARIO).")
        if self.resend_api_key and not self.email_remetente:
            raise ConfiguracaoInvalida(
                "Com RESEND_API_KEY definida, informe EMAIL_REMETENTE verificado no Resend."
            )
        if not 5 <= self.redefinicao_expira_minutos <= 60:
            raise ConfiguracaoInvalida(
                "REDEFINICAO_EXPIRA_MINUTOS precisa estar entre 5 e 60."
            )
        if not 1 <= self.token_horas <= 168:
            raise ConfiguracaoInvalida("TOKEN_HORAS precisa estar entre 1 e 168.")


@lru_cache
def obter_configuracao() -> Configuracao:
    """Devolve a configuração da aplicação, carregada uma única vez."""
    return Configuracao.do_ambiente()

"""Configuração da aplicação, a partir de variáveis de ambiente.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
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
    secret_key: str = ""
    token_horas: int = 8
    origens_permitidas: tuple[str, ...] = ()
    cookie_seguro: bool = False
    cookie_samesite: str = "lax"
    # E-mail dos lembretes (Dia 6). SMTP_HOST vazio = e-mails só aparecem no terminal.
    smtp_host: str = ""
    smtp_porta: int = 587
    smtp_usuario: str = ""
    smtp_senha: str = ""
    email_remetente: str = ""
    site_url: str = "http://localhost:5173"
    # Produtos (Dia 7). Endereço público DESTA API: vai na URL completa das fotos.
    api_base_url: str = "http://localhost:8000"
    # Pasta onde ficam as fotos (a subpasta "products" é criada dentro dela).
    uploads_dir: str = "uploads"
    # Instagram (Dia 13). Token vazio = o carrossel do site mostra só o botão "Ver no Instagram".
    instagram_token: str = ""
    instagram_usuario: str = "mecanico_jorge_pa"
    instagram_quantidade: int = 12
    instagram_cache_minutos: int = 10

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
            site_url=os.getenv("SITE_URL", "http://localhost:5173").strip().rstrip("/"),
            api_base_url=os.getenv("API_BASE_URL", "http://localhost:8000").strip().rstrip("/"),
            uploads_dir=os.getenv("UPLOADS_DIR", "uploads").strip() or "uploads",
            instagram_token=os.getenv("INSTAGRAM_TOKEN", "").strip(),
            instagram_usuario=os.getenv("INSTAGRAM_USUARIO", "mecanico_jorge_pa").strip().lstrip("@"),
            instagram_quantidade=_ler_inteiro("INSTAGRAM_QUANTIDADE", 12),
            instagram_cache_minutos=_ler_inteiro("INSTAGRAM_CACHE_MINUTOS", 10),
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

    @property
    def perfil_do_instagram(self) -> str:
        """Endereço do perfil no Instagram (o botão "Ver no Instagram" abre este link)."""
        return f"https://www.instagram.com/{self.instagram_usuario}/"

    def validar(self) -> None:
        """Confere tudo de uma vez, na subida da API: melhor falhar logo do que no primeiro login."""
        _ = (self.url_banco, self.chave_secreta, self.origens, self.politica_samesite, self.url_do_site, self.url_da_api)
        if self.smtp_host and not 1 <= self.smtp_porta <= 65535:
            raise ConfiguracaoInvalida("SMTP_PORTA precisa estar entre 1 e 65535.")
        if self.smtp_host and not (self.email_remetente or self.smtp_usuario):
            raise ConfiguracaoInvalida("Com SMTP_HOST definido, informe EMAIL_REMETENTE (ou SMTP_USUARIO).")
        if not 1 <= self.instagram_quantidade <= 25:
            raise ConfiguracaoInvalida("INSTAGRAM_QUANTIDADE precisa estar entre 1 e 25.")
        if not 1 <= self.instagram_cache_minutos <= 1440:
            raise ConfiguracaoInvalida("INSTAGRAM_CACHE_MINUTOS precisa estar entre 1 e 1440.")
        if not self.instagram_usuario or "/" in self.instagram_usuario or " " in self.instagram_usuario:
            raise ConfiguracaoInvalida("INSTAGRAM_USUARIO precisa ser só o nome do perfil (ex.: mecanico_jorge_pa).")
        if not 1 <= self.token_horas <= 168:
            raise ConfiguracaoInvalida("TOKEN_HORAS precisa estar entre 1 e 168.")


@lru_cache
def obter_configuracao() -> Configuracao:
    """Devolve a configuração da aplicação, carregada uma única vez."""
    return Configuracao.do_ambiente()

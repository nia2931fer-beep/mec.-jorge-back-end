"""Entidade Novidade: um lançamento, novidade, promoção ou aviso da oficina.

Quem escreve: o administrador. Quem lê: o cliente LOGADO (área privada).
Os nomes dos campos são em inglês de propósito, como nos produtos e serviços: o front lê esses nomes.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text, true
from sqlalchemy.orm import validates

from app.core.datas import agora_utc
from app.core.exceptions import ValorInvalido
from app.db.database import Base

TAMANHO_MAXIMO_TITULO = 120
TAMANHO_MAXIMO_RESUMO = 300     # texto curto da lista
TAMANHO_MAXIMO_TEXTO = 5000     # texto completo

# Tipos permitidos. O front usa o MESMO nome para filtrar e para a etiqueta colorida.
TIPOS_PERMITIDOS = ("lancamento", "novidade", "promocao", "aviso")
TIPO_PADRAO = "novidade"

# A foto tem rota própria; o id e a data de cadastro nunca mudam.
CAMPOS_EDITAVEIS = ("title", "summary", "body", "kind", "published_at", "active")


class Novidade(Base):
    """Novidade publicada pelo administrador."""

    __tablename__ = "news"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(TAMANHO_MAXIMO_TITULO), nullable=False)
    summary = Column(String(TAMANHO_MAXIMO_RESUMO), nullable=False, default="")
    body = Column(Text, nullable=False, default="")
    kind = Column(String(20), nullable=False, default=TIPO_PADRAO, index=True)
    # Caminho RELATIVO da foto, ex.: "/uploads/news/abc123.jpg". Vazio = sem foto.
    image = Column(String(255), nullable=False, default="")
    # Quando a novidade PASSA A APARECER. Data futura = agendada. A lista ordena por ela.
    published_at = Column(DateTime(timezone=True), nullable=False, default=agora_utc, index=True)
    # False = escondida, sem apagar do banco (dá para reativar).
    active = Column(Boolean, nullable=False, default=True, server_default=true(), index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=agora_utc)

    def __init__(
        self,
        *,
        title: str,
        summary: str | None = "",
        body: str | None = "",
        kind: str | None = TIPO_PADRAO,
        image: str = "",
        published_at: datetime | None = None,
        active: bool = True,
    ) -> None:
        """Cria uma novidade. Sem `published_at`, vale "agora" (aparece na hora)."""
        self.title = title
        self.summary = summary
        self.body = body
        self.kind = kind
        self.image = image or ""
        self.published_at = published_at
        self.active = active

    # ------------------------------ comportamentos ------------------------------
    def esconder(self) -> None:
        self.active = False

    def reativar(self) -> None:
        self.active = True

    def definir_imagem(self, caminho: str) -> None:
        self.image = caminho

    def esta_publicada(self, agora: datetime) -> bool:
        """Ativa E com a data de publicação já chegada. É a regra do que o cliente pode ver."""
        return self.active and _com_fuso(self.published_at) <= agora

    def atualizar(self, **campos: object) -> None:
        """Altera SÓ os campos informados; campo fora de CAMPOS_EDITAVEIS é recusado."""
        for nome, valor in campos.items():
            if nome not in CAMPOS_EDITAVEIS:
                raise ValorInvalido(f"O campo '{nome}' não pode ser alterado.")
            setattr(self, nome, valor)  # passa pelo @validates do campo

    # ------------------------------ validações ------------------------------
    @validates("title")
    def _validar_title(self, _campo: str, valor: str) -> str:
        titulo = valor.strip() if isinstance(valor, str) else ""
        if not titulo:
            raise ValorInvalido("Informe o título da novidade.")
        if len(titulo) > TAMANHO_MAXIMO_TITULO:
            raise ValorInvalido(f"O título pode ter no máximo {TAMANHO_MAXIMO_TITULO} caracteres.")
        return titulo

    @validates("summary")
    def _validar_summary(self, _campo: str, valor: str | None) -> str:
        texto = (valor or "").strip()
        if len(texto) > TAMANHO_MAXIMO_RESUMO:
            raise ValorInvalido(f"O resumo pode ter no máximo {TAMANHO_MAXIMO_RESUMO} caracteres.")
        return texto

    @validates("body")
    def _validar_body(self, _campo: str, valor: str | None) -> str:
        texto = (valor or "").strip()
        if len(texto) > TAMANHO_MAXIMO_TEXTO:
            raise ValorInvalido(f"O texto pode ter no máximo {TAMANHO_MAXIMO_TEXTO} caracteres.")
        return texto

    @validates("kind")
    def _validar_kind(self, _campo: str, valor: str | None) -> str:
        tipo = (valor or "").strip() or TIPO_PADRAO  # vazio = tipo padrão
        if tipo not in TIPOS_PERMITIDOS:
            raise ValorInvalido("Escolha um tipo da lista.")
        return tipo

    @validates("published_at")
    def _validar_published_at(self, _campo: str, valor: datetime | None) -> datetime:
        if valor is None:
            return agora_utc()  # sem data = publica agora
        if not isinstance(valor, datetime):
            raise ValorInvalido("Informe uma data de publicação válida.")
        return _com_fuso(valor)  # guarda SEMPRE com fuso (UTC)

    @validates("active")
    def _validar_active(self, _campo: str, valor: object) -> bool:
        if not isinstance(valor, bool):
            raise ValorInvalido("O campo 'active' precisa ser verdadeiro ou falso.")
        return valor

    def __repr__(self) -> str:
        return f"<Novidade id={self.id} title={self.title!r} kind={self.kind} active={self.active}>"


def _com_fuso(data: datetime) -> datetime:
    """Data sem fuso (o SQLite devolve assim) é tratada como UTC; com fuso, vai para UTC."""
    if data.tzinfo is None:
        return data.replace(tzinfo=timezone.utc)
    return data.astimezone(timezone.utc)

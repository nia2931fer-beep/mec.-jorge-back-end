"""Infraestrutura de banco: engine, fábrica de sessões e a classe Base do ORM."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import obter_configuracao


def _opcoes_do_engine(url: str) -> dict[str, Any]:
    """O SQLAlchemy precisa de opções diferentes para SQLite e PostgreSQL.
    """
    if url.startswith("sqlite"):
        return {
            "connect_args": {"check_same_thread": False},
            "poolclass": StaticPool,
        }
    return {"pool_pre_ping": True}


_url = obter_configuracao().url_banco
engine = create_engine(_url, echo=False, **_opcoes_do_engine(_url))
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()


def criar_tabelas() -> None:
    """Cria as tabelas do banco de dados, caso não existam.
    """
    from app import models  # noqa: F401  (registra os modelos no metadata)

    Base.metadata.create_all(bind=engine)
    _acrescentar_colunas_novas()


# Colunas criadas DEPOIS da primeira versão do banco: (tabela, coluna, definição SQL).
# `create_all` só cria tabelas que NÃO existem; ele não acrescenta coluna em tabela antiga.
# Sem isto, o banco do Render (que já tem a tabela "products") daria erro "coluna inexistente".
# O comando é o mesmo no SQLite e no PostgreSQL, e a lista é fixa (nada vem do usuário).
COLUNAS_NOVAS = (
    ("products", "section", "VARCHAR(60) NOT NULL DEFAULT 'Outros'"),
)


def _acrescentar_colunas_novas() -> None:
    """Acrescenta as colunas de COLUNAS_NOVAS que ainda faltam. Pode rodar quantas vezes quiser."""
    olhador = inspect(engine)
    for tabela, coluna, definicao in COLUNAS_NOVAS:
        if not olhador.has_table(tabela):
            continue  # tabela nova: o create_all acabou de criá-la já com a coluna
        existentes = {c["name"] for c in olhador.get_columns(tabela)}
        if coluna not in existentes:
            with engine.begin() as conexao:  # begin(): confirma (commit) no fim
                conexao.execute(text(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {definicao}"))


def obter_sessao() -> Generator[Session, None, None]:
    """Fornece uma sessão de banco de dados para uso em um contexto `with` ou como dependência do FastAPI.
    """
    sessao = SessionLocal()
    try:
        yield sessao
    finally:
        sessao.close()

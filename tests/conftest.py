"""Preparação dos testes: ambiente isolado (banco em memória e chave de teste).

ATENÇÃO À ORDEM: estas variáveis são definidas AQUI, antes de qualquer teste importar
`app.main`. Por isso os testes nunca encostam no seu banco de verdade (todo_list.db)
nem no seu .env: variáveis já definidas no ambiente têm prioridade sobre o .env.
"""

import os

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "chave-de-teste-" + "x" * 40
os.environ["ORIGENS_PERMITIDAS"] = "http://localhost:5173"
os.environ["COOKIE_SEGURO"] = "false"
os.environ["COOKIE_SAMESITE"] = "lax"
# Compatibilidade com o nome antigo da variável; a aplicação usa 120 minutos fixos.
os.environ["TOKEN_HORAS"] = "2"

CHAVE_DE_TESTE = os.environ["SECRET_KEY"]


import pytest  # noqa: E402


@pytest.fixture
def cliente():
    """Um navegador de mentira: banco vazio, hasher rápido e limitadores novos.

    Fica aqui no conftest para todos os testes de API usarem o mesmo.
    """
    pytest.importorskip("fastapi")
    pytest.importorskip("sqlalchemy")
    pytest.importorskip("bcrypt")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    from app.api.dependencies import obter_hasher, obter_limitador, obter_limitador_mensagens
    from app.core.limitador import LimitadorDeTentativas
    from app.db.database import Base, criar_tabelas, engine
    from app.main import app
    from tests.ajudantes import HashFake

    Base.metadata.drop_all(bind=engine)
    criar_tabelas()
    limitador_login = LimitadorDeTentativas()
    limitador_mensagens = LimitadorDeTentativas()
    app.dependency_overrides[obter_hasher] = lambda: HashFake()
    app.dependency_overrides[obter_limitador] = lambda: limitador_login
    app.dependency_overrides[obter_limitador_mensagens] = lambda: limitador_mensagens
    with TestClient(app) as navegador:
        yield navegador
    app.dependency_overrides.clear()

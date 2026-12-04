"""Preparação dos testes: ambiente isolado (banco em memória e chave de teste).

ATENÇÃO À ORDEM: estas variáveis são definidas AQUI, antes de qualquer teste importar
`app.main`. Por isso os testes nunca encostam no seu banco de verdade (todo_list.db)
nem no seu .env: variáveis já definidas no ambiente têm prioridade sobre o .env.
"""

import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "chave-de-teste-" + "x" * 40
os.environ["ORIGENS_PERMITIDAS"] = "http://localhost:5173"
os.environ["COOKIE_SEGURO"] = "false"
os.environ["COOKIE_SAMESITE"] = "lax"
os.environ["TOKEN_HORAS"] = "8"
os.environ["RESEND_API_KEY"] = ""
os.environ["EMAIL_REMETENTE"] = ""
os.environ["FRONTEND_URL"] = "http://localhost:5173"
os.environ["REDEFINICAO_EXPIRA_MINUTOS"] = "30"
os.environ["SMTP_HOST"] = ""
os.environ["SMTP_PORTA"] = "587"
os.environ["SMTP_USUARIO"] = ""
os.environ["SMTP_SENHA"] = ""
os.environ["SITE_URL"] = "http://localhost:5173"
# Produtos (Dia 7): fotos vão para uma pasta TEMPORÁRIA (some sozinha), nunca para a sua uploads/.
os.environ["API_BASE_URL"] = "http://testserver"
os.environ["UPLOADS_DIR"] = tempfile.mkdtemp(prefix="uploads-de-teste-")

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

    from app.api.dependencies import (
        obter_hasher,
        obter_limitador,
        obter_limitador_conta,
        obter_limitador_mensagens,
        obter_limitador_redefinicao,
    )
    from app.core.limitador import LimitadorDeTentativas
    from app.db.database import Base, criar_tabelas, engine
    from app.main import app
    from tests.ajudantes import HashFake

    Base.metadata.drop_all(bind=engine)
    criar_tabelas()
    limitador_login = LimitadorDeTentativas()
    limitador_mensagens = LimitadorDeTentativas()
    limitador_conta = LimitadorDeTentativas()
    limitador_redefinicao = LimitadorDeTentativas()
    app.dependency_overrides[obter_hasher] = lambda: HashFake()
    app.dependency_overrides[obter_limitador] = lambda: limitador_login
    app.dependency_overrides[obter_limitador_mensagens] = lambda: limitador_mensagens
    app.dependency_overrides[obter_limitador_conta] = lambda: limitador_conta
    app.dependency_overrides[obter_limitador_redefinicao] = lambda: limitador_redefinicao
    with TestClient(app) as navegador:
        yield navegador
    app.dependency_overrides.clear()

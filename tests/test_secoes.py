"""Testes das regras de seção (puras) e da entidade/tabela. Os de banco rodam no seu PC."""

import pytest

from app.core.secoes import SECAO_PADRAO, sugerir_secao


# ------------------------------ sugerir_secao (sem banco) ------------------------------
@pytest.mark.parametrize("nome, categoria, esperada", [
    ("Óleo 15W40", "Óleos e Fluidos", "Óleos de motor"),
    ("OLEO 5W30", "", "Óleos de motor"),
    ("Óleo lubrificante sintético", "Lubrificantes", "Óleos de motor"),
    ("Fluido de freio DOT 3", "Óleos e Fluidos", "Fluidos"),        # "fluido" vem antes de "freio"
    ("Água desmineralizada 1L", "", "Fluidos"),
    ("Aditivo radiador", "", "Fluidos"),
    ("Filtro de ar", "Filtros", "Filtros"),
    ("Pastilha de freio", "Freios", "Freios"),
    ("Disco de freio", "", "Freios"),
    ("Amortecedor", "Suspensão", "Suspensão"),
    ("Bateria 60Ah", "Elétrica", "Elétrica"),
    ("Tapete automotivo", "Acessórios", SECAO_PADRAO),
    ("", "", SECAO_PADRAO),
])
def test_sugerir_secao(nome, categoria, esperada):
    assert sugerir_secao(nome, categoria) == esperada


# ------------------------------ entidade ------------------------------
def test_entidade_secao_padrao_limpeza_e_limite():
    pytest.importorskip("sqlalchemy")
    from app.core.exceptions import ValorInvalido
    from app.models import Produto

    assert Produto(name="X", category="Y").section == "Outros"
    assert Produto(name="X", category="Y", section="  Óleos   de motor ").section == "Óleos de motor"
    assert Produto(name="X", category="Y", section="   ").section == "Outros"
    produto = Produto(name="X", category="Y")
    produto.atualizar(section="Fluidos")
    assert produto.section == "Fluidos"
    with pytest.raises(ValorInvalido):
        Produto(name="X", category="Y", section="s" * 61)


# ------------------------------ migração da coluna ------------------------------
def test_banco_antigo_ganha_a_coluna_section_sem_perder_dados():
    """Simula o banco do Render: tabela "products" criada ANTES do Dia 14 (sem a coluna)."""
    pytest.importorskip("sqlalchemy")
    from sqlalchemy import create_engine, inspect, text

    from app.db import database

    antigo = create_engine("sqlite:///:memory:")
    with antigo.begin() as c:
        c.execute(text("CREATE TABLE products (id INTEGER PRIMARY KEY, name VARCHAR(120) NOT NULL, category VARCHAR(60) NOT NULL)"))
        c.execute(text("INSERT INTO products (name, category) VALUES ('Óleo 15W40', 'Óleos e Fluidos')"))

    original = database.engine
    database.engine = antigo  # a função usa o engine do módulo
    try:
        database._acrescentar_colunas_novas()
        database._acrescentar_colunas_novas()  # rodar de novo não pode dar erro
    finally:
        database.engine = original

    assert "section" in {c["name"] for c in inspect(antigo).get_columns("products")}
    with antigo.connect() as c:
        assert c.execute(text("SELECT name, section FROM products")).all() == [("Óleo 15W40", "Outros")]

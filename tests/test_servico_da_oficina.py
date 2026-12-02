"""Regras da entidade ServicoDaOficina e do contrato (não precisam de banco nem de HTTP)."""

import pytest

pytest.importorskip("sqlalchemy")

from app.core.exceptions import ValorInvalido  # noqa: E402
from app.models.servico_da_oficina import ICONES_PERMITIDOS, ServicoDaOficina  # noqa: E402


def test_titulo_e_limpo_e_obrigatorio():
    assert ServicoDaOficina(title="  Freios ").title == "Freios"
    with pytest.raises(ValorInvalido):
        ServicoDaOficina(title="   ")


def test_icone_vazio_vira_padrao_e_invalido_e_recusado():
    assert ServicoDaOficina(title="A", icon="").icon == "wrench"
    with pytest.raises(ValorInvalido):
        ServicoDaOficina(title="A", icon="foguete")


def test_todos_os_icones_da_lista_sao_aceitos():
    for nome in ICONES_PERMITIDOS:
        assert ServicoDaOficina(title="A", icon=nome).icon == nome


def test_active_so_aceita_booleano():
    servico = ServicoDaOficina(title="A")
    with pytest.raises(ValorInvalido):
        servico.active = None
    servico.esconder()
    assert servico.active is False
    servico.reativar()
    assert servico.active is True


def test_atualizar_recusa_campo_estranho():
    with pytest.raises(ValorInvalido):
        ServicoDaOficina(title="A").atualizar(id=5)


def test_limites_de_tamanho():
    with pytest.raises(ValorInvalido):
        ServicoDaOficina(title="A", description="x" * 501)
    with pytest.raises(ValorInvalido):
        ServicoDaOficina(title="A", details="x" * 4001)

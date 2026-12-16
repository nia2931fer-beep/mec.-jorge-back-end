"""Testes dos schemas do caixa (só Pydantic)."""

from decimal import Decimal

import pytest

pytest.importorskip("pydantic")
pytest.importorskip("email_validator")
from pydantic import ValidationError  # noqa: E402

from app.core.caixa import Tipo  # noqa: E402
from app.schemas.caixa import CancelamentoIn, MovimentoCreate  # noqa: E402


def test_lancamento_valido_em_camel_case_e_em_python():
    dados = MovimentoCreate(tipo="entrada", valor=100.1, descricao="  Venda de óleo ")
    assert dados.tipo is Tipo.ENTRADA and dados.valor == Decimal("100.1") and dados.descricao == "Venda de óleo"


def test_descricao_e_opcional():
    assert MovimentoCreate(tipo="abertura", valor=60).descricao == ""


def test_tipo_desconhecido_e_recusado():
    with pytest.raises(ValidationError):
        MovimentoCreate(tipo="doacao", valor=10)


@pytest.mark.parametrize("valor", [-1, "abc", "10.123", 10**10])
def test_valores_ruins_sao_recusados(valor):
    with pytest.raises(ValidationError):
        MovimentoCreate(tipo="entrada", valor=valor)


def test_descricao_longa_demais_e_recusada():
    with pytest.raises(ValidationError):
        MovimentoCreate(tipo="entrada", valor=1, descricao="x" * 201)


def test_motivo_do_cancelamento_e_obrigatorio_e_sem_espacos_nas_pontas():
    assert CancelamentoIn(motivo="  Valor errado ").motivo == "Valor errado"
    for ruim in ("", "ab", "   "):
        with pytest.raises(ValidationError):
            CancelamentoIn(motivo=ruim)

"""Regras da entidade MovimentoDeCaixa (não precisam de banco nem de HTTP)."""

from datetime import date

import pytest

pytest.importorskip("sqlalchemy")

from app.core.exceptions import ValorInvalido  # noqa: E402
from app.models.movimento_de_caixa import MovimentoDeCaixa  # noqa: E402


def novo(**mudancas):
    dados = {"tipo": "entrada", "valor_centavos": 1000, "usuario_id": 1, "usuario_nome": "Jorge"}
    return MovimentoDeCaixa(**{**dados, **mudancas})


def test_lancamento_valido_usa_o_dia_de_hoje_e_nasce_ativo():
    movimento = novo(descricao="  Venda  ")
    assert movimento.descricao == "Venda" and movimento.cancelado is False
    assert isinstance(movimento.dia, date) and movimento.criado_em is not None


def test_tipo_desconhecido_e_recusado():
    with pytest.raises(ValorInvalido):
        novo(tipo="doacao")


def test_entrada_e_saida_de_zero_sao_recusadas_mas_abertura_e_fechamento_aceitam():
    for tipo in ("entrada", "saida"):
        with pytest.raises(ValorInvalido):
            novo(tipo=tipo, valor_centavos=0)
    assert novo(tipo="abertura", valor_centavos=0).valor_centavos == 0
    assert novo(tipo="fechamento", valor_centavos=0).valor_centavos == 0


@pytest.mark.parametrize("valor", [-1, 100_000_000, 10.5, "10", True])
def test_valor_invalido_e_recusado(valor):
    with pytest.raises(ValorInvalido):
        novo(valor_centavos=valor)


def test_descricao_longa_demais_e_recusada():
    with pytest.raises(ValorInvalido):
        novo(descricao="x" * 201)


def test_cancelar_guarda_quem_quando_e_por_que():
    movimento = novo()
    movimento.cancelar("  Digitei o valor errado ", "Liliam")
    assert movimento.cancelado is True and movimento.cancelado_por == "Liliam"
    assert movimento.motivo_cancelamento == "Digitei o valor errado" and movimento.cancelado_em is not None


@pytest.mark.parametrize("motivo", ["", "  ", "ab", "x" * 201])
def test_cancelar_exige_motivo_de_tamanho_valido(motivo):
    movimento = novo()
    with pytest.raises(ValorInvalido):
        movimento.cancelar(motivo, "Liliam")
    assert movimento.cancelado is False  # nada mudou

"""Testes das regras puras do caixa (app/core/caixa.py). Não precisam de banco nem de HTTP."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.core.caixa import (
    Tipo,
    calcular_linhas,
    conferir_cancelamento,
    conferir_lancamento,
    formatar_reais,
    ler_mes,
    montar_semanas,
    para_centavos,
    semanas_do_mes,
    situacao_do_caixa,
    Situacao,
)
from app.core.exceptions import (
    CaixaFechado,
    CaixaJaAberto,
    CancelamentoNaoPermitido,
    MovimentoJaCancelado,
    SaldoInsuficiente,
    ValorInvalido,
)

_proximo_id = 0


@dataclass
class Mov:
    """Lançamento de mentira, com só o que as regras leem."""

    tipo: str
    valor_centavos: int
    id: int = 0
    dia: date = date(2026, 12, 1)
    cancelado: bool = False
    criado_em: datetime = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


def seq(*itens, dia=date(2026, 12, 1)):
    """Monta uma sequência com ids crescentes: seq(("abertura", 6000), ("saida", 1000))."""
    return [Mov(tipo, valor, id=i + 1, dia=dia) for i, (tipo, valor) in enumerate(itens)]


# ------------------------------ dinheiro ------------------------------
def test_para_centavos_e_exato():
    assert para_centavos(Decimal("100.50")) == 10050
    assert para_centavos(Decimal("0.1")) + para_centavos(Decimal("0.2")) == 30  # com float daria 0.30000000000000004
    assert para_centavos(100) == 10000


def test_para_centavos_recusa_fracao_de_centavo():
    with pytest.raises(ValorInvalido):
        para_centavos(Decimal("10.005"))


def test_formatar_reais_usa_ponto_nos_milhares_e_virgula_nos_centavos():
    assert formatar_reais(123456) == "R$ 1.234,56"
    assert formatar_reais(5) == "R$ 0,05"
    assert formatar_reais(-1000) == "-R$ 10,00"


# ------------------------------ situação e saldo ------------------------------
def test_caixa_sem_lancamentos_esta_fechado():
    assert situacao_do_caixa([]).aberto is False


def test_saldo_e_abertura_mais_entradas_menos_saidas():
    situacao = situacao_do_caixa(seq(("abertura", 6000), ("saida", 1000), ("saida", 2000), ("entrada", 10000), ("entrada", 5000)))
    assert situacao.aberto is True and situacao.saldo_centavos == 18000


def test_fechamento_fecha_o_caixa():
    situacao = situacao_do_caixa(seq(("abertura", 6000), ("fechamento", 6000)))
    assert situacao.aberto is False and situacao.saldo_centavos == 0


def test_exemplo_do_cliente_fechamento_200_sobra_20():
    """abertura 60, saídas 10 e 20, entradas 100 e 50 => esperado 180; contado 200 => sobra 20."""
    linhas = calcular_linhas(seq(
        ("abertura", 6000), ("saida", 1000), ("saida", 2000), ("entrada", 10000), ("entrada", 5000), ("fechamento", 20000)
    ))
    assert [linha.saldo_apos for linha in linhas] == [6000, 5000, 3000, 13000, 18000, 20000]
    fechamento = linhas[-1]
    assert (fechamento.esperado, fechamento.diferenca) == (18000, 2000)


def test_fechamento_com_falta_tem_diferenca_negativa():
    linhas = calcular_linhas(seq(("abertura", 6000), ("entrada", 1000), ("fechamento", 6500)))
    assert linhas[-1].diferenca == -500


def test_cancelados_nao_entram_na_conta():
    movs = seq(("abertura", 6000), ("entrada", 9999), ("saida", 1000))
    movs[1].cancelado = True
    linhas = calcular_linhas(movs)
    assert linhas[1].saldo_apos is None and linhas[2].saldo_apos == 5000


# ------------------------------ lançar ------------------------------
ABERTO = Situacao(aberto=True, saldo_centavos=5000)
FECHADO = Situacao()


def test_abrir_com_o_caixa_ja_aberto_e_recusado():
    with pytest.raises(CaixaJaAberto):
        conferir_lancamento(Tipo.ABERTURA, 1000, ABERTO)


@pytest.mark.parametrize("tipo", [Tipo.ENTRADA, Tipo.SAIDA, Tipo.FECHAMENTO])
def test_sem_abertura_nada_alem_de_abrir(tipo):
    with pytest.raises(CaixaFechado):
        conferir_lancamento(tipo, 1000, FECHADO)


def test_abertura_e_fechamento_aceitam_zero_mas_entrada_e_saida_nao():
    conferir_lancamento(Tipo.ABERTURA, 0, FECHADO)
    conferir_lancamento(Tipo.FECHAMENTO, 0, ABERTO)
    for tipo in (Tipo.ENTRADA, Tipo.SAIDA):
        with pytest.raises(ValorInvalido):
            conferir_lancamento(tipo, 0, ABERTO)


def test_valor_negativo_e_acima_do_teto_sao_recusados():
    with pytest.raises(ValorInvalido):
        conferir_lancamento(Tipo.ENTRADA, -1, ABERTO)
    with pytest.raises(ValorInvalido):
        conferir_lancamento(Tipo.ENTRADA, 100_000_000, ABERTO)


def test_saida_maior_que_o_saldo_e_recusada_e_igual_ao_saldo_passa():
    with pytest.raises(SaldoInsuficiente) as erro:
        conferir_lancamento(Tipo.SAIDA, 5001, ABERTO)
    assert "R$ 50,00" in erro.value.mensagem
    conferir_lancamento(Tipo.SAIDA, 5000, ABERTO)


# ------------------------------ cancelar ------------------------------
def test_cancelar_entrada_com_caixa_aberto_pode():
    movs = seq(("abertura", 6000), ("entrada", 1000), ("saida", 500))
    conferir_cancelamento(movs[1], movs)


def test_cancelar_lancamento_de_caixa_ja_fechado_e_recusado():
    movs = seq(("abertura", 6000), ("entrada", 1000), ("fechamento", 7000))
    with pytest.raises(CancelamentoNaoPermitido) as erro:
        conferir_cancelamento(movs[1], movs)
    assert "fechamento" in erro.value.mensagem


def test_cancelar_fechamento_so_se_for_o_ultimo():
    movs = seq(("abertura", 6000), ("fechamento", 6000), ("abertura", 1000))
    with pytest.raises(CancelamentoNaoPermitido):
        conferir_cancelamento(movs[1], movs)
    conferir_cancelamento(movs[2], movs)  # a última abertura pode


def test_cancelar_abertura_com_lancamentos_depois_e_recusado():
    movs = seq(("abertura", 6000), ("entrada", 1000))
    with pytest.raises(CancelamentoNaoPermitido):
        conferir_cancelamento(movs[0], movs)


def test_cancelar_entrada_que_deixaria_saldo_negativo_e_recusado():
    movs = seq(("abertura", 1000), ("entrada", 5000), ("saida", 5500))
    with pytest.raises(SaldoInsuficiente):
        conferir_cancelamento(movs[1], movs)


def test_cancelar_duas_vezes_e_recusado():
    movs = seq(("abertura", 1000), ("entrada", 500))
    movs[1].cancelado = True
    with pytest.raises(MovimentoJaCancelado):
        conferir_cancelamento(movs[1], movs)


# ------------------------------ meses e semanas ------------------------------
def test_semanas_de_dezembro_de_2026_vao_de_segunda_a_domingo_cortadas_no_mes():
    assert semanas_do_mes(2026, 12) == [
        (1, date(2026, 12, 1), date(2026, 12, 6)),    # terça a domingo
        (2, date(2026, 12, 7), date(2026, 12, 13)),
        (3, date(2026, 12, 14), date(2026, 12, 20)),
        (4, date(2026, 12, 21), date(2026, 12, 27)),
        (5, date(2026, 12, 28), date(2026, 12, 31)),  # segunda a quinta
    ]


def test_mes_que_comeca_na_segunda_tem_semana_inteira():
    # Junho/2026 começa numa segunda-feira
    assert semanas_do_mes(2026, 6)[0] == (1, date(2026, 6, 1), date(2026, 6, 7))


def test_fevereiro_bissexto_termina_no_dia_29():
    assert semanas_do_mes(2028, 2)[-1][2] == date(2028, 2, 29)


def test_ler_mes():
    assert ler_mes("2026-12", date(2026, 1, 1)) == (2026, 12)
    assert ler_mes(None, date(2026, 12, 8)) == (2026, 12)
    assert ler_mes("", date(2026, 12, 8)) == (2026, 12)
    for ruim in ("2026-13", "dezembro", "2026/12", "2026-1-1", "1999-05"):
        with pytest.raises(ValorInvalido):
            ler_mes(ruim, date(2026, 12, 8))


def test_montar_semanas_agrupa_por_dia_e_soma_sem_contar_cancelados():
    movs = [
        Mov("abertura", 6000, id=1, dia=date(2026, 12, 1)),
        Mov("saida", 1000, id=2, dia=date(2026, 12, 1)),
        Mov("entrada", 9999, id=3, dia=date(2026, 12, 1), cancelado=True),
        Mov("fechamento", 5500, id=4, dia=date(2026, 12, 1)),
        Mov("abertura", 5500, id=5, dia=date(2026, 12, 8)),
        Mov("entrada", 2000, id=6, dia=date(2026, 12, 8)),
        Mov("fechamento", 7500, id=7, dia=date(2026, 12, 8)),
    ]
    semanas = montar_semanas(2026, 12, calcular_linhas(movs))
    s1, s2, s3 = semanas[0], semanas[1], semanas[2]
    assert len(s1.linhas) == 4 and len(s2.linhas) == 3 and s3.linhas == []  # semana vazia continua na lista
    t1 = s1.totais
    assert (t1.aberturas, t1.saidas, t1.entradas, t1.fechamentos) == (6000, 1000, 0, 5500)
    assert (t1.esperado, t1.diferenca, t1.qtd_fechamentos) == (5000, 500, 1)  # contado 55 contra esperado 50
    t2 = s2.totais
    assert (t2.entradas, t2.esperado, t2.diferenca) == (2000, 7500, 0)

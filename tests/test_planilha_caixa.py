"""Testes da planilha Excel do caixa: gera o arquivo e lê de volta para conferir o conteúdo."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from io import BytesIO

import pytest

openpyxl = pytest.importorskip("openpyxl")

from app.core.caixa import calcular_linhas, montar_semanas  # noqa: E402
from app.core.planilha_caixa import gerar_planilha  # noqa: E402


@dataclass
class Mov:
    id: int
    tipo: str
    valor_centavos: int
    dia: date
    descricao: str = ""
    usuario_nome: str = "Jorge"
    cancelado: bool = False
    motivo_cancelamento: str = ""
    criado_em: datetime = datetime(2026, 12, 1, 15, 30, tzinfo=timezone.utc)  # 12:30 em Brasília


def planilha_de_exemplo():
    movs = [
        Mov(1, "abertura", 6000, date(2026, 12, 1)),
        Mov(2, "saida", 1000, date(2026, 12, 1), descricao="Café"),
        Mov(3, "entrada", 9999, date(2026, 12, 1), cancelado=True, motivo_cancelamento="Digitei errado"),
        Mov(4, "entrada", 10000, date(2026, 12, 1)),
        Mov(5, "fechamento", 15500, date(2026, 12, 1)),
    ]
    semanas = montar_semanas(2026, 12, calcular_linhas(movs))
    return openpyxl.load_workbook(BytesIO(gerar_planilha(2026, 12, semanas)))


def test_tem_uma_aba_de_resumo_e_uma_por_semana():
    assert planilha_de_exemplo().sheetnames == ["Resumo", "Semana 1", "Semana 2", "Semana 3", "Semana 4", "Semana 5"]


def test_resumo_traz_os_totais_da_semana_e_do_mes():
    resumo = planilha_de_exemplo()["Resumo"]
    assert resumo["A2"].value == "Dezembro de 2026"
    # linha 5 = semana 1: aberturas, entradas, saídas, fechamentos, esperado, diferença
    assert [resumo.cell(row=5, column=c).value for c in range(3, 9)] == [60, 100, 10, 155, 150, 5]
    assert resumo.cell(row=5, column=9).value == 1
    assert resumo["A10"].value == "Total do mês"
    assert [resumo.cell(row=10, column=c).value for c in range(3, 9)] == [60, 100, 10, 155, 150, 5]


def test_aba_da_semana_lista_os_lancamentos_com_saldo_e_marca_o_cancelado():
    semana = planilha_de_exemplo()["Semana 1"]
    assert semana["A1"].value == "Semana 1 — 01/12 a 06/12"
    tipos = [semana.cell(row=r, column=3).value for r in range(4, 9)]
    assert tipos == ["Abertura de caixa", "Saída de dinheiro", "Entrada de dinheiro", "Entrada de dinheiro", "Fechamento de caixa"]
    assert [semana.cell(row=r, column=5).value for r in range(4, 9)] == [60, 50, None, 150, 155]
    assert semana.cell(row=6, column=10).value == "Cancelado — Digitei errado"
    assert semana.cell(row=6, column=4).font.strike is True
    assert semana.cell(row=8, column=2).value == "12:30"           # hora de Brasília, não UTC
    assert (semana.cell(row=8, column=6).value, semana.cell(row=8, column=7).value) == (150, 5)


def test_semana_sem_lancamentos_avisa():
    assert planilha_de_exemplo()["Semana 3"]["A4"].value == "Sem lançamentos nesta semana."


def test_valores_sao_numeros_e_nao_texto():
    semana = planilha_de_exemplo()["Semana 1"]
    assert isinstance(semana.cell(row=4, column=4).value, (int, float))

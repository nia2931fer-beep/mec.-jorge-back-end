"""Monta a planilha Excel (.xlsx) do caixa de um mês.

Este arquivo só DESENHA a planilha: recebe as semanas já calculadas (app/core/caixa.py)
e devolve os bytes do arquivo. Não conhece banco nem HTTP, então dá para testá-lo sozinho.

COMO A PLANILHA FICA:
  - Aba "Resumo": uma linha por semana (abertura, entradas, saídas, fechamento, esperado,
    diferença) e o total do mês.
  - Uma aba "Semana 1", "Semana 2"... com TODOS os lançamentos da semana, em ordem,
    e o saldo do caixa depois de cada um. Lançamentos cancelados aparecem riscados,
    com o motivo, e NÃO entram nas somas.

Os valores são números de verdade (não texto): dá para somar, filtrar e fazer gráfico no Excel.
"""

from __future__ import annotations

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

from app.core.caixa import MESES, ROTULOS, Linha, Semana, Tipo, em_reais
from app.core.datas import para_horario_brasil

# Formato de moeda do Excel. O Excel mostra "R$ 1.234,56" no idioma do computador do usuário.
FORMATO_REAIS = '"R$" #,##0.00;[Red]-"R$" #,##0.00'

COR_DO_TOPO = PatternFill("solid", fgColor="1F2937")      # cinza-escuro
COR_DO_TOTAL = PatternFill("solid", fgColor="E5E7EB")     # cinza-claro
FONTE_DO_TOPO = Font(bold=True, color="FFFFFF")
FONTE_CANCELADO = Font(strike=True, color="9CA3AF")
BORDA = Border(bottom=Side(style="thin", color="D1D5DB"))


def _cabecalho(planilha, linha: int, titulos: list[str]) -> None:
    """Escreve a linha de títulos das colunas."""
    for coluna, titulo in enumerate(titulos, start=1):
        celula = planilha.cell(row=linha, column=coluna, value=titulo)
        celula.fill, celula.font = COR_DO_TOPO, FONTE_DO_TOPO
        celula.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    planilha.row_dimensions[linha].height = 32


def _larguras(planilha, larguras: list[int]) -> None:
    for coluna, largura in enumerate(larguras, start=1):
        planilha.column_dimensions[get_column_letter(coluna)].width = largura


def _ajustar_impressao(planilha) -> None:
    """Imprime na horizontal, com todas as colunas cabendo na largura da folha."""
    planilha.page_setup.orientation = "landscape"
    planilha.page_setup.fitToWidth = 1
    planilha.page_setup.fitToHeight = 0  # 0 = quantas folhas de altura precisar
    planilha.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)


def _periodo(semana: Semana) -> str:
    return f"{semana.inicio:%d/%m} a {semana.fim:%d/%m}"


def _aba_resumo(planilha, ano: int, mes: int, semanas: list[Semana]) -> None:
    planilha.title = "Resumo"
    planilha["A1"] = "Controle de caixa — Mecânico Jorge"
    planilha["A1"].font = Font(bold=True, size=14)
    planilha["A2"] = f"{MESES[mes - 1].capitalize()} de {ano}"
    planilha["A2"].font = Font(size=11, color="6B7280")

    titulos = ["Semana", "Período", "Aberturas", "Entradas", "Saídas",
               "Fechamentos (contado)", "Esperado nos fechamentos", "Diferença (sobra +/falta −)", "Qtd. de fechamentos"]
    _cabecalho(planilha, 4, titulos)

    linha = 5
    soma = [0] * 7
    for semana in semanas:
        t = semana.totais
        valores = [t.aberturas, t.entradas, t.saidas, t.fechamentos, t.esperado, t.diferenca]
        planilha.cell(row=linha, column=1, value=f"Semana {semana.numero}")
        planilha.cell(row=linha, column=2, value=_periodo(semana))
        for coluna, centavos in enumerate(valores, start=3):
            celula = planilha.cell(row=linha, column=coluna, value=em_reais(centavos))
            celula.number_format = FORMATO_REAIS
        planilha.cell(row=linha, column=9, value=t.qtd_fechamentos)
        for coluna in range(1, 10):
            planilha.cell(row=linha, column=coluna).border = BORDA
        for indice, centavos in enumerate(valores):
            soma[indice] += centavos
        soma[6] += t.qtd_fechamentos
        linha += 1

    # Linha do total do mês
    planilha.cell(row=linha, column=1, value="Total do mês")
    for coluna in range(1, 10):
        planilha.cell(row=linha, column=coluna).fill = COR_DO_TOTAL
        planilha.cell(row=linha, column=coluna).font = Font(bold=True)
    for coluna, centavos in enumerate(soma[:6], start=3):
        celula = planilha.cell(row=linha, column=coluna, value=em_reais(centavos))
        celula.number_format = FORMATO_REAIS
    planilha.cell(row=linha, column=9, value=soma[6])

    planilha.cell(row=linha + 2, column=1,
                  value="Semanas vão de segunda a domingo e são cortadas no começo e no fim do mês. "
                        "Lançamentos cancelados não entram nas somas.").font = Font(italic=True, color="6B7280")
    planilha.freeze_panes = "A5"
    _larguras(planilha, [14, 16, 16, 16, 16, 22, 24, 26, 18])
    _ajustar_impressao(planilha)


def _linha_do_movimento(planilha, numero_da_linha: int, linha: Linha) -> None:
    """Escreve um lançamento na aba da semana."""
    m = linha.movimento
    momento = para_horario_brasil(m.criado_em)
    tipo = ROTULOS[Tipo(m.tipo)]
    situacao = "Válido"
    if m.cancelado:
        situacao = f"Cancelado — {m.motivo_cancelamento}" if m.motivo_cancelamento else "Cancelado"

    celulas = [
        m.dia, momento.strftime("%H:%M"), tipo, em_reais(m.valor_centavos), em_reais(linha.saldo_apos),
        em_reais(linha.esperado), em_reais(linha.diferenca), m.descricao or "", m.usuario_nome, situacao,
    ]
    for coluna, valor in enumerate(celulas, start=1):
        celula = planilha.cell(row=numero_da_linha, column=coluna, value=valor)
        celula.border = BORDA
        if coluna == 1:
            celula.number_format = "DD/MM/YYYY"
        elif coluna in (8, 10):
            celula.alignment = Alignment(indent=1)  # afasta o texto do número da coluna ao lado
        elif coluna in (4, 5, 6, 7):
            celula.number_format = FORMATO_REAIS
        if m.cancelado:
            celula.font = FONTE_CANCELADO


def _aba_semana(planilha, semana: Semana) -> None:
    planilha.title = f"Semana {semana.numero}"
    planilha["A1"] = f"Semana {semana.numero} — {_periodo(semana)}"
    planilha["A1"].font = Font(bold=True, size=13)

    _cabecalho(planilha, 3, ["Data", "Hora", "Tipo", "Valor", "Saldo após", "Esperado (fechamento)",
                             "Diferença (fechamento)", "Descrição", "Lançado por", "Situação"])
    linha = 4
    if not semana.linhas:
        planilha.cell(row=linha, column=1, value="Sem lançamentos nesta semana.").font = Font(italic=True, color="6B7280")
        linha += 1
    for item in semana.linhas:
        _linha_do_movimento(planilha, linha, item)
        linha += 1

    # Bloco de totais da semana
    t = semana.totais
    linha += 1
    for rotulo, centavos in (
        ("Aberturas", t.aberturas), ("Entradas", t.entradas), ("Saídas", t.saidas),
        ("Fechamentos (contado)", t.fechamentos), ("Esperado nos fechamentos", t.esperado),
        ("Diferença (sobra +/falta −)", t.diferenca),
    ):
        planilha.cell(row=linha, column=3, value=rotulo).font = Font(bold=True)
        celula = planilha.cell(row=linha, column=4, value=em_reais(centavos))
        celula.number_format = FORMATO_REAIS
        celula.font = Font(bold=True)
        linha += 1

    planilha.freeze_panes = "A4"
    _larguras(planilha, [13, 8, 28, 16, 16, 22, 22, 34, 22, 34])
    _ajustar_impressao(planilha)


def gerar_planilha(ano: int, mes: int, semanas: list[Semana]) -> bytes:
    """Gera o arquivo .xlsx do mês e devolve os bytes (a rota entrega ao navegador)."""
    arquivo = Workbook()
    _aba_resumo(arquivo.active, ano, mes, semanas)
    for semana in semanas:
        _aba_semana(arquivo.create_sheet(), semana)
    memoria = BytesIO()
    arquivo.save(memoria)
    return memoria.getvalue()

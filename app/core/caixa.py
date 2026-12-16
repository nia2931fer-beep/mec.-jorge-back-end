"""Regras do CAIXA da oficina (abertura, entradas, saídas e fechamento).

Este arquivo é PURO: não importa banco, nem HTTP, nem Excel. Recebe lançamentos e devolve
contas e decisões. Por isso dá para testá-lo sem subir nada (veja tests/test_caixa_regras.py).

COMO O CAIXA FUNCIONA (a "máquina de estados"):

      fechado ──abertura──▶ ABERTO ──entrada/saída──▶ ABERTO ──fechamento──▶ fechado

  - Só abre se estiver fechado. Entrada, saída e fechamento só com o caixa aberto.
  - Saldo esperado = abertura + entradas − saídas.
  - No fechamento, o administrador DIGITA o valor contado; o sistema compara com o esperado
    e mostra a diferença (sobra = positiva, falta = negativa).
  - Dinheiro é sempre guardado em CENTAVOS (inteiro). Com número quebrado (float),
    0,1 + 0,2 dá 0,30000000000000004; com centavos inteiros a conta fecha exata.

PARA ACRESCENTAR UM TIPO NOVO DE LANÇAMENTO (a lista de opções ainda vai crescer):
  1) acrescente o tipo em `Tipo` e o nome dele em `ROTULOS`;
  2) diga em `EFEITO_NO_SALDO` se soma (+1), subtrai (-1) ou não mexe (0) no saldo;
  3) se ele tiver uma regra própria (como a abertura), trate-o em `conferir_lancamento`.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any, Iterable, Sequence

from app.core.exceptions import (
    CaixaFechado,
    CaixaJaAberto,
    CancelamentoNaoPermitido,
    MovimentoJaCancelado,
    SaldoInsuficiente,
    ValorInvalido,
)


class Tipo(str, Enum):
    """Tipos de lançamento. O texto à direita é o que viaja no JSON e fica gravado no banco."""

    ABERTURA = "abertura"
    ENTRADA = "entrada"
    SAIDA = "saida"
    FECHAMENTO = "fechamento"


# Como o tipo aparece para a pessoa (tela e Excel).
ROTULOS: dict[Tipo, str] = {
    Tipo.ABERTURA: "Abertura de caixa",
    Tipo.ENTRADA: "Entrada de dinheiro",
    Tipo.SAIDA: "Saída de dinheiro",
    Tipo.FECHAMENTO: "Fechamento de caixa",
}

# Efeito no saldo: +1 soma, -1 subtrai, 0 não mexe (o fechamento só CONFERE o saldo).
EFEITO_NO_SALDO: dict[Tipo, int] = {
    Tipo.ABERTURA: 0,    # a abertura DEFINE o saldo inicial (tratada à parte)
    Tipo.ENTRADA: +1,
    Tipo.SAIDA: -1,
    Tipo.FECHAMENTO: 0,
}

# Tipos que aceitam valor zero (caixa aberto vazio, ou contado vazio). Entrada e saída de R$ 0 não fazem sentido.
ACEITAM_ZERO = (Tipo.ABERTURA, Tipo.FECHAMENTO)

# Teto de segurança: R$ 999.999,99. Barra erro de digitação (ex.: um zero a mais, vários).
VALOR_MAXIMO_CENTAVOS = 99_999_999

MESES = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
)


# ------------------------------ dinheiro ------------------------------
def para_centavos(valor: Decimal | int | str) -> int:
    """Converte reais em centavos inteiros: Decimal('100.50') -> 10050."""
    decimal = Decimal(str(valor))
    centavos = decimal * 100
    if centavos != centavos.to_integral_value():
        raise ValorInvalido("O valor aceita no máximo 2 casas decimais (centavos).")
    return int(centavos)


def em_reais(centavos: int | None) -> float | None:
    """Converte centavos em reais para o JSON: 10050 -> 100.5 (None continua None)."""
    return None if centavos is None else centavos / 100


def formatar_reais(centavos: int) -> str:
    """Texto para mensagens: 123456 -> 'R$ 1.234,56' (negativo: '-R$ 10,00')."""
    sinal = "-" if centavos < 0 else ""
    inteiro, resto = divmod(abs(centavos), 100)
    return f"{sinal}R$ {inteiro:,}".replace(",", ".") + f",{resto:02d}"


# ------------------------------ situação do caixa ------------------------------
@dataclass(frozen=True)
class Situacao:
    """Como o caixa está agora."""

    aberto: bool = False
    saldo_centavos: int = 0           # saldo esperado (só faz sentido com o caixa aberto)
    aberto_desde: datetime | None = None


@dataclass(frozen=True)
class Linha:
    """Um lançamento + as contas feitas em volta dele (para a tela e para o Excel)."""

    movimento: Any
    saldo_apos: int | None = None     # saldo do caixa logo depois deste lançamento
    esperado: int | None = None       # só no fechamento: quanto DEVERIA haver
    diferenca: int | None = None      # só no fechamento: contado − esperado


def _tipo(movimento: Any) -> Tipo:
    return Tipo(movimento.tipo)


def calcular_linhas(movimentos: Iterable[Any]) -> list[Linha]:
    """Percorre os lançamentos EM ORDEM e calcula o saldo depois de cada um.

    Os cancelados aparecem na lista (a auditoria precisa deles) mas NÃO entram na conta.
    Cada movimento precisa ter: tipo, valor_centavos e cancelado.
    """
    linhas: list[Linha] = []
    aberto = False
    saldo = 0
    for movimento in movimentos:
        if movimento.cancelado:
            linhas.append(Linha(movimento))
            continue
        tipo = _tipo(movimento)
        valor = movimento.valor_centavos
        esperado = diferenca = None
        if tipo is Tipo.ABERTURA:
            aberto, saldo = True, valor
        elif tipo is Tipo.FECHAMENTO:
            esperado = saldo
            diferenca = valor - saldo
            aberto, saldo = False, 0
            linhas.append(Linha(movimento, valor, esperado, diferenca))
            continue
        elif aberto:
            saldo += EFEITO_NO_SALDO[tipo] * valor
        linhas.append(Linha(movimento, saldo if aberto else None, esperado, diferenca))
    return linhas


def situacao_do_caixa(movimentos_ativos: Iterable[Any]) -> Situacao:
    """O caixa está aberto? Quanto há nele? (recebe só os lançamentos NÃO cancelados, em ordem)."""
    aberto = False
    saldo = 0
    desde: datetime | None = None
    for movimento in movimentos_ativos:
        tipo = _tipo(movimento)
        if tipo is Tipo.ABERTURA:
            aberto, saldo, desde = True, movimento.valor_centavos, movimento.criado_em
        elif tipo is Tipo.FECHAMENTO:
            aberto, saldo, desde = False, 0, None
        elif aberto:
            saldo += EFEITO_NO_SALDO[tipo] * movimento.valor_centavos
    return Situacao(aberto, saldo, desde)


# ------------------------------ regras de cada ação ------------------------------
def conferir_lancamento(tipo: Tipo, valor_centavos: int, situacao: Situacao) -> None:
    """Decide se um lançamento NOVO pode ser feito agora. Levanta o erro certo se não puder.

    Raises:
        ValorInvalido: valor negativo, zero onde não pode, ou acima do teto.
        CaixaJaAberto: abertura com o caixa já aberto.
        CaixaFechado: entrada, saída ou fechamento com o caixa fechado.
        SaldoInsuficiente: saída maior que o dinheiro que está no caixa.
    """
    if valor_centavos < 0:
        raise ValorInvalido("O valor não pode ser negativo.")
    if valor_centavos == 0 and tipo not in ACEITAM_ZERO:
        raise ValorInvalido("O valor precisa ser maior que zero.")
    if valor_centavos > VALOR_MAXIMO_CENTAVOS:
        raise ValorInvalido(f"O valor máximo é {formatar_reais(VALOR_MAXIMO_CENTAVOS)}.")

    if tipo is Tipo.ABERTURA:
        if situacao.aberto:
            raise CaixaJaAberto()
        return
    if not situacao.aberto:
        raise CaixaFechado()
    if tipo is Tipo.SAIDA and valor_centavos > situacao.saldo_centavos:
        raise SaldoInsuficiente(
            f"A saída é maior do que o dinheiro que está no caixa ({formatar_reais(situacao.saldo_centavos)})."
        )


def _saldo_ficaria_negativo(movimentos_ativos: Sequence[Any]) -> bool:
    """Simula a sequência e diz se em algum momento o saldo ficaria abaixo de zero."""
    aberto = False
    saldo = 0
    for movimento in movimentos_ativos:
        tipo = _tipo(movimento)
        if tipo is Tipo.ABERTURA:
            aberto, saldo = True, movimento.valor_centavos
        elif tipo is Tipo.FECHAMENTO:
            aberto, saldo = False, 0
        elif aberto:
            saldo += EFEITO_NO_SALDO[tipo] * movimento.valor_centavos
            if saldo < 0:
                return True
    return False


def conferir_cancelamento(alvo: Any, ativos_da_sessao: Sequence[Any]) -> None:
    """Decide se um lançamento pode ser cancelado.

    `ativos_da_sessao` = os lançamentos NÃO cancelados, em ordem, a partir da abertura
    do caixa a que o alvo pertence (inclui o próprio alvo).

    Regras:
      - já cancelado -> 409;
      - ABERTURA ou FECHAMENTO: só o ÚLTIMO lançamento ativo (senão a sequência do caixa quebra);
      - ENTRADA ou SAÍDA: só enquanto o caixa está aberto. Para corrigir um caixa já fechado,
        cancele primeiro o fechamento (assim o fechamento é refeito com a conta certa);
      - nunca deixar o saldo negativo no meio do caminho.
    """
    if alvo.cancelado:
        raise MovimentoJaCancelado()
    tipo = _tipo(alvo)
    posteriores = [m for m in ativos_da_sessao if m.id > alvo.id]

    if tipo in (Tipo.ABERTURA, Tipo.FECHAMENTO):
        if posteriores:
            nome = "a abertura" if tipo is Tipo.ABERTURA else "o fechamento"
            raise CancelamentoNaoPermitido(
                f"Só dá para cancelar {nome} se ele for o último lançamento. "
                "Cancele primeiro os lançamentos feitos depois dele."
            )
        return

    if any(_tipo(m) is Tipo.FECHAMENTO for m in posteriores):
        raise CancelamentoNaoPermitido(
            "Este lançamento é de um caixa já fechado. Para corrigi-lo, cancele primeiro o "
            "fechamento e depois este lançamento."
        )
    if _saldo_ficaria_negativo([m for m in ativos_da_sessao if m.id != alvo.id]):
        raise SaldoInsuficiente(
            "Cancelar este lançamento deixaria o caixa com saldo negativo em algum momento. "
            "Cancele antes as saídas feitas depois dele."
        )


# ------------------------------ meses e semanas ------------------------------
def ler_mes(texto: str | None, hoje: date) -> tuple[int, int]:
    """Lê 'AAAA-MM' (ex.: '2026-12'). Sem texto = o mês de hoje.

    Raises:
        ValorInvalido: se o formato estiver errado.
    """
    if not texto:
        return hoje.year, hoje.month
    try:
        ano_txt, mes_txt = texto.strip().split("-")
        ano, mes = int(ano_txt), int(mes_txt)
        date(ano, mes, 1)  # confere se o mês existe
    except ValueError:
        raise ValorInvalido("Informe o mês no formato AAAA-MM, por exemplo 2026-12.") from None
    if not 2000 <= ano <= 2100:
        raise ValorInvalido("Informe um ano entre 2000 e 2100.")
    return ano, mes


def limites_do_mes(ano: int, mes: int) -> tuple[date, date]:
    """Primeiro e último dia do mês."""
    return date(ano, mes, 1), date(ano, mes, calendar.monthrange(ano, mes)[1])


def semanas_do_mes(ano: int, mes: int) -> list[tuple[int, date, date]]:
    """Divide o mês em semanas de SEGUNDA a DOMINGO, cortadas nas pontas do mês.

    Dezembro de 2026 começa numa terça: a semana 1 vai de 01/12 (ter) a 06/12 (dom),
    a semana 2 de 07/12 a 13/12, e assim por diante. A última termina no dia 31.
    Devolve [(número, primeiro_dia, último_dia), ...].
    """
    primeiro, ultimo = limites_do_mes(ano, mes)
    semanas: list[tuple[int, date, date]] = []
    inicio = primeiro
    while inicio <= ultimo:
        fim = min(inicio + timedelta(days=6 - inicio.weekday()), ultimo)  # weekday(): segunda = 0
        semanas.append((len(semanas) + 1, inicio, fim))
        inicio = fim + timedelta(days=1)
    return semanas


@dataclass
class Totais:
    """Somas de uma semana (só lançamentos NÃO cancelados), em centavos."""

    aberturas: int = 0
    entradas: int = 0
    saidas: int = 0
    fechamentos: int = 0   # soma do que foi CONTADO nos fechamentos
    esperado: int = 0      # soma do que DEVERIA haver nesses fechamentos
    diferenca: int = 0     # fechamentos − esperado (sobra +, falta −)
    qtd_fechamentos: int = 0


@dataclass
class Semana:
    numero: int
    inicio: date
    fim: date
    linhas: list[Linha] = field(default_factory=list)
    totais: Totais = field(default_factory=Totais)


def montar_semanas(ano: int, mes: int, linhas: Iterable[Linha]) -> list[Semana]:
    """Agrupa as linhas do mês por semana e soma cada semana.

    Semana sem nenhum lançamento aparece mesmo assim (vazia): quem olha a tabela vê que
    não houve movimento, em vez de achar que a semana sumiu.
    """
    semanas = [Semana(numero, inicio, fim) for numero, inicio, fim in semanas_do_mes(ano, mes)]
    for linha in linhas:
        dia = linha.movimento.dia
        for semana in semanas:
            if semana.inicio <= dia <= semana.fim:
                semana.linhas.append(linha)
                break
    for semana in semanas:
        totais = semana.totais
        for linha in semana.linhas:
            movimento = linha.movimento
            if movimento.cancelado:
                continue
            tipo = _tipo(movimento)
            if tipo is Tipo.ABERTURA:
                totais.aberturas += movimento.valor_centavos
            elif tipo is Tipo.ENTRADA:
                totais.entradas += movimento.valor_centavos
            elif tipo is Tipo.SAIDA:
                totais.saidas += movimento.valor_centavos
            elif tipo is Tipo.FECHAMENTO:
                totais.fechamentos += movimento.valor_centavos
                totais.esperado += linha.esperado or 0
                totais.diferenca += linha.diferenca or 0
                totais.qtd_fechamentos += 1
    return semanas

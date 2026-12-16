"""Operações do caixa: lançar, cancelar, ver a situação e montar o mês.

As REGRAS (o que pode e o que não pode) ficam em app/core/caixa.py, em funções puras.
Este serviço só orquestra: busca os dados no repositório, pergunta às regras e grava.
Não conhece HTTP.
"""

from __future__ import annotations

from decimal import Decimal

from app.core.caixa import (
    MESES,
    Linha,
    Semana,
    Situacao,
    Tipo,
    calcular_linhas,
    conferir_cancelamento,
    conferir_lancamento,
    ler_mes,
    limites_do_mes,
    montar_semanas,
    para_centavos,
    situacao_do_caixa,
)
from app.core.datas import hoje_no_brasil
from app.core.exceptions import MovimentoNaoEncontrado
from app.core.planilha_caixa import gerar_planilha
from app.models import MovimentoDeCaixa, Usuario
from app.repositories import MovimentoDeCaixaRepositorio


class CaixaServico:
    """Regras de uso do caixa pelo administrador."""

    def __init__(self, repositorio: MovimentoDeCaixaRepositorio) -> None:
        self._repositorio = repositorio

    # ------------------------------ situação ------------------------------
    def situacao(self) -> Situacao:
        """O caixa está aberto? Quanto há nele?"""
        return situacao_do_caixa(self._repositorio.listar_ativos_desde_ultima_abertura())

    @staticmethod
    def tipos_permitidos(situacao: Situacao) -> list[Tipo]:
        """O que dá para lançar agora: fechado só abre; aberto, tudo menos abrir de novo."""
        if situacao.aberto:
            return [Tipo.ENTRADA, Tipo.SAIDA, Tipo.FECHAMENTO]
        return [Tipo.ABERTURA]

    # ------------------------------ lançar ------------------------------
    def lancar(self, tipo: Tipo, valor: Decimal, descricao: str, usuario: Usuario) -> Linha:
        """Faz um lançamento novo. Devolve a linha já com o saldo (e, no fechamento, esperado e diferença).

        Raises:
            ValorInvalido: valor fora do aceito.
            CaixaJaAberto / CaixaFechado: o tipo não combina com a situação do caixa (409).
            SaldoInsuficiente: saída maior que o saldo (422).
        """
        centavos = para_centavos(valor)
        ativos = self._repositorio.listar_ativos_desde_ultima_abertura()
        situacao = situacao_do_caixa(ativos)
        conferir_lancamento(tipo, centavos, situacao)

        movimento = MovimentoDeCaixa(
            tipo=tipo.value,
            valor_centavos=centavos,
            descricao=descricao,
            usuario_id=usuario.id,
            usuario_nome=usuario.nome,
        )
        salvo = self._repositorio.salvar(movimento)
        # Recalcula com o lançamento novo para devolver saldo/esperado/diferença certinhos.
        linhas = calcular_linhas([*ativos, salvo] if tipo is not Tipo.ABERTURA else [salvo])
        return linhas[-1]

    # ------------------------------ cancelar ------------------------------
    def cancelar(self, movimento_id: int, motivo: str, usuario: Usuario) -> Linha:
        """Cancela um lançamento (ele continua no banco, marcado como cancelado).

        Raises:
            MovimentoNaoEncontrado: id inexistente (404).
            MovimentoJaCancelado / CancelamentoNaoPermitido: regra do caixa (409).
            SaldoInsuficiente: o saldo ficaria negativo (422).
        """
        movimento = self._repositorio.buscar_por_id(movimento_id)
        if movimento is None:
            raise MovimentoNaoEncontrado()
        sessao = self._repositorio.listar_ativos_da_sessao_de(movimento.id)
        conferir_cancelamento(movimento, sessao)
        movimento.cancelar(motivo, usuario.nome)
        self._repositorio.salvar(movimento)
        return Linha(movimento)

    # ------------------------------ o mês ------------------------------
    def montar_mes(self, texto_do_mes: str | None) -> tuple[int, int, list[Semana]]:
        """Lançamentos do mês, divididos em semanas e somados.

        Raises:
            ValorInvalido: se o mês não estiver no formato AAAA-MM.
        """
        ano, mes = ler_mes(texto_do_mes, hoje_no_brasil())
        inicio, fim = limites_do_mes(ano, mes)
        movimentos = self._repositorio.listar_do_periodo_com_contexto(inicio, fim)
        todas = calcular_linhas(movimentos)
        do_mes = [linha for linha in todas if inicio <= linha.movimento.dia <= fim]  # o contexto só serviu para a conta
        return ano, mes, montar_semanas(ano, mes, do_mes)

    def gerar_excel(self, texto_do_mes: str | None) -> tuple[bytes, str]:
        """Planilha do mês. Devolve (bytes, nome_do_arquivo)."""
        ano, mes, semanas = self.montar_mes(texto_do_mes)
        return gerar_planilha(ano, mes, semanas), f"caixa-{ano}-{mes:02d}.xlsx"

    @staticmethod
    def titulo_do_mes(ano: int, mes: int) -> str:
        return f"{MESES[mes - 1].capitalize()} de {ano}"

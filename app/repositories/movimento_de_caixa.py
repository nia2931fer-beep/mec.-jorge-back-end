"""Acesso aos dados do caixa."""

from __future__ import annotations

from datetime import date

from sqlalchemy import and_, or_

from app.core.caixa import Tipo
from app.models import MovimentoDeCaixa
from app.repositories.base import RepositorioBase

M = MovimentoDeCaixa  # nome curto, só para as consultas ficarem legíveis


class MovimentoDeCaixaRepositorio(RepositorioBase[MovimentoDeCaixa]):
    """Acesso aos dados de lançamentos do caixa. Aqui só há SQL; nenhuma regra de negócio."""

    @property
    def modelo(self) -> type[MovimentoDeCaixa]:
        return MovimentoDeCaixa

    def _ultima_abertura_ativa_ate(self, limite_id: int | None = None) -> MovimentoDeCaixa | None:
        """A abertura NÃO cancelada mais recente (com id até `limite_id`, se informado)."""
        consulta = self._sessao.query(M).filter(M.tipo == Tipo.ABERTURA.value, M.cancelado.is_(False))
        if limite_id is not None:
            consulta = consulta.filter(M.id <= limite_id)
        return consulta.order_by(M.id.desc()).first()

    def listar_ativos_desde_ultima_abertura(self) -> list[MovimentoDeCaixa]:
        """Lançamentos válidos da abertura mais recente até agora (é com eles que se vê se o caixa está aberto)."""
        abertura = self._ultima_abertura_ativa_ate()
        if abertura is None:
            return []
        return self._ativos_a_partir_de(abertura.id)

    def listar_ativos_da_sessao_de(self, movimento_id: int) -> list[MovimentoDeCaixa]:
        """Lançamentos válidos a partir da abertura a que o lançamento pertence (usado ao cancelar)."""
        abertura = self._ultima_abertura_ativa_ate(movimento_id)
        return self._ativos_a_partir_de(abertura.id if abertura else movimento_id)

    def _ativos_a_partir_de(self, primeiro_id: int) -> list[MovimentoDeCaixa]:
        return (
            self._sessao.query(M)
            .filter(M.id >= primeiro_id, M.cancelado.is_(False))
            .order_by(M.id)
            .all()
        )

    def listar_do_periodo_com_contexto(self, inicio: date, fim: date) -> list[MovimentoDeCaixa]:
        """Lançamentos do período (cancelados inclusive) + os de um caixa que já estava aberto antes dele.

        Por quê o "contexto": se o caixa abriu no dia 30/11 e fechou no dia 01/12, para calcular o
        saldo do dia 01/12 precisamos também dos lançamentos de 30/11. A rota só MOSTRA os do período.
        """
        # Há caixa aberto na virada do período? (última abertura antes do início, sem fechamento depois)
        anterior = (
            self._sessao.query(M)
            .filter(M.tipo == Tipo.ABERTURA.value, M.cancelado.is_(False), M.dia < inicio)
            .order_by(M.id.desc())
            .first()
        )
        primeiro_id_do_contexto: int | None = None
        if anterior is not None:
            fechou = (
                self._sessao.query(M.id)
                .filter(M.tipo == Tipo.FECHAMENTO.value, M.cancelado.is_(False), M.id > anterior.id, M.dia < inicio)
                .first()
            )
            if fechou is None:
                primeiro_id_do_contexto = anterior.id

        no_periodo = and_(M.dia >= inicio, M.dia <= fim)
        if primeiro_id_do_contexto is not None:
            condicao = or_(no_periodo, and_(M.id >= primeiro_id_do_contexto, M.dia < inicio))
        else:
            condicao = no_periodo
        return self._sessao.query(M).filter(condicao).order_by(M.id).all()

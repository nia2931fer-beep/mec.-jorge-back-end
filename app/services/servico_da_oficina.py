"""Operações com os serviços da oficina: ver (público) e administrar (admin)."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import ServicoNaoEncontrado
from app.models import ServicoDaOficina
from app.repositories import ServicoDaOficinaRepositorio


class ServicoDaOficinaServico:
    """Regras dos serviços. Não conhece HTTP: quem fala HTTP é o router."""

    def __init__(self, repositorio: ServicoDaOficinaRepositorio) -> None:
        self._repositorio = repositorio

    # ------------------------------ leitura ------------------------------
    def listar_publicos(self) -> list[ServicoDaOficina]:
        """Só os ativos: é o que o visitante vê."""
        return self._repositorio.listar_ativos()

    def listar_todos(self) -> list[ServicoDaOficina]:
        """Todos, inclusive os escondidos (painel do admin)."""
        return self._repositorio.listar_todos()

    def buscar_publicos(self, termo: str) -> list[ServicoDaOficina]:
        """Busca somente serviços ativos, sem expor itens escondidos do painel."""
        return self._repositorio.buscar_publicos(termo)

    def obter_publico(self, servico_id: int) -> ServicoDaOficina:
        """Um serviço para a tela "Saiba mais". Escondido = inexistente (404).

        Raises:
            ServicoNaoEncontrado: se o id não existe ou o serviço está escondido.
        """
        servico = self._obter(servico_id)
        if not servico.active:
            raise ServicoNaoEncontrado()
        return servico

    # ------------------------------ escrita (admin) ------------------------------
    def criar(self, dados: dict[str, Any]) -> ServicoDaOficina:
        """Cadastra um serviço novo.

        Raises:
            ValorInvalido: se algum campo não passa nas regras da entidade.
        """
        return self._repositorio.salvar(ServicoDaOficina(**dados))

    def atualizar(self, servico_id: int, campos: dict[str, Any]) -> ServicoDaOficina:
        """Altera só os campos enviados. `{"active": True}` reativa um serviço escondido.

        Raises:
            ServicoNaoEncontrado: se o id não existe.
            ValorInvalido: se algum valor não passa nas regras da entidade.
        """
        servico = self._obter(servico_id)
        servico.atualizar(**campos)
        return self._repositorio.salvar(servico)

    def esconder(self, servico_id: int) -> None:
        """Tira o serviço do site SEM apagar do banco (reversível).

        Raises:
            ServicoNaoEncontrado: se o id não existe.
        """
        servico = self._obter(servico_id)
        servico.esconder()
        self._repositorio.salvar(servico)

    def _obter(self, servico_id: int) -> ServicoDaOficina:
        servico = self._repositorio.buscar_por_id(servico_id)
        if servico is None:
            raise ServicoNaoEncontrado()
        return servico

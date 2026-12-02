"""Operações com as novidades: ler (cliente logado) e administrar (admin)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.core.datas import agora_utc
from app.core.exceptions import NovidadeNaoEncontrada
from app.core.imagens import ArmazenamentoDeImagens
from app.models import Novidade
from app.repositories import NovidadeRepositorio

TAMANHO_DA_PAGINA = 20


class NovidadeServico:
    """Regras das novidades. Não conhece HTTP: quem fala HTTP é o router."""

    def __init__(self, repositorio: NovidadeRepositorio, armazenamento: ArmazenamentoDeImagens) -> None:
        self._repositorio = repositorio
        self._armazenamento = armazenamento

    # ------------------------------ leitura ------------------------------
    def listar_publicadas(
        self, tipo: str | None = None, pagina: int = 1, agora: datetime | None = None
    ) -> list[Novidade]:
        """Lista paginada do que já foi publicado. `agora` é parâmetro para o teste não depender do relógio."""
        return self._repositorio.listar_publicadas(
            agora or agora_utc(),
            tipo=tipo,
            limite=TAMANHO_DA_PAGINA,
            deslocamento=(max(pagina, 1) - 1) * TAMANHO_DA_PAGINA,
        )

    def listar_todas(self) -> list[Novidade]:
        """Todas, inclusive escondidas e agendadas (painel do admin)."""
        return self._repositorio.listar_todas()

    def obter_publicada(self, novidade_id: int, agora: datetime | None = None) -> Novidade:
        """Uma novidade para o cliente. Escondida OU ainda agendada = inexistente (404).

        Raises:
            NovidadeNaoEncontrada: se o id não existe, está escondida ou ainda não foi publicada.
        """
        novidade = self._obter(novidade_id)
        if not novidade.esta_publicada(agora or agora_utc()):
            raise NovidadeNaoEncontrada()
        return novidade

    def url_da_imagem(self, caminho: str) -> str:
        """Caminho guardado no banco -> URL completa para o <img>."""
        return self._armazenamento.url(caminho)

    # ------------------------------ escrita (admin) ------------------------------
    def criar(self, dados: dict[str, Any]) -> Novidade:
        """Cadastra uma novidade (sem foto: a foto vai depois, por outra rota).

        Raises:
            ValorInvalido: se algum campo não passa nas regras da entidade.
        """
        return self._repositorio.salvar(Novidade(**dados))

    def atualizar(self, novidade_id: int, campos: dict[str, Any]) -> Novidade:
        """Altera só os campos enviados. `{"active": True}` reativa uma novidade escondida."""
        novidade = self._obter(novidade_id)
        novidade.atualizar(**campos)
        return self._repositorio.salvar(novidade)

    def esconder(self, novidade_id: int) -> None:
        """Tira do ar SEM apagar do banco (reversível)."""
        novidade = self._obter(novidade_id)
        novidade.esconder()
        self._repositorio.salvar(novidade)

    def trocar_imagem(self, novidade_id: int, tipo: str | None, dados: bytes) -> Novidade:
        """Valida e guarda a foto nova, e só então apaga a antiga (a ordem protege a foto antiga)."""
        novidade = self._obter(novidade_id)
        caminho_novo = self._armazenamento.salvar(tipo, dados)
        caminho_antigo = novidade.image
        novidade.definir_imagem(caminho_novo)
        salva = self._repositorio.salvar(novidade)
        self._armazenamento.apagar(caminho_antigo)
        return salva

    def _obter(self, novidade_id: int) -> Novidade:
        novidade = self._repositorio.buscar_por_id(novidade_id)
        if novidade is None:
            raise NovidadeNaoEncontrada()
        return novidade

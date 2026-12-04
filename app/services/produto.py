"""Operações com o catálogo de produtos: ver (público) e administrar (admin)."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import ProdutoNaoEncontrado
from app.core.imagens import ArmazenamentoDeImagens
from app.models import Produto
from app.repositories import ProdutoRepositorio


class ProdutoServico:
    """Regras do catálogo. Não conhece HTTP: quem fala HTTP é o router."""

    def __init__(self, repositorio: ProdutoRepositorio, armazenamento: ArmazenamentoDeImagens) -> None:
        self._repositorio = repositorio
        self._armazenamento = armazenamento

    # ------------------------------ leitura ------------------------------
    def listar_publicos(self) -> list[Produto]:
        """Só os produtos ativos: é o que o visitante vê."""
        return self._repositorio.listar_ativos()

    def listar_todos(self) -> list[Produto]:
        """Todos, inclusive os escondidos (painel do admin)."""
        return self._repositorio.listar_todos()

    def buscar_publicos(self, termo: str) -> list[Produto]:
        """Busca somente produtos ativos, sem expor itens escondidos do painel."""
        return self._repositorio.buscar_publicos(termo)

    def obter_publico(self, produto_id: int) -> Produto:
        """Um produto para a página de detalhe do site (Dia 8).

        Produto ESCONDIDO é tratado como inexistente: o visitante não pode descobrir,
        pelo endereço, um produto que a Liliam tirou do site. (O admin enxerga os
        escondidos pela lista /products/all.)

        Raises:
            ProdutoNaoEncontrado: se o id não existe ou o produto está escondido.
        """
        produto = self._obter(produto_id)
        if not produto.active:
            raise ProdutoNaoEncontrado()
        return produto

    def url_da_imagem(self, caminho: str) -> str:
        """Caminho guardado no banco -> URL completa para o <img> do site."""
        return self._armazenamento.url(caminho)

    # ------------------------------ escrita (admin) ------------------------------
    def criar(self, dados: dict[str, Any]) -> Produto:
        """Cadastra um produto novo (sem foto: a foto é enviada depois, por outra rota).

        Raises:
            ValorInvalido: se algum campo não passa nas regras da entidade.
        """
        return self._repositorio.salvar(Produto(**dados))

    def atualizar(self, produto_id: int, campos: dict[str, Any]) -> Produto:
        """Altera só os campos enviados. `{"active": True}` reativa um produto escondido.

        Raises:
            ProdutoNaoEncontrado: se o id não existe.
            ValorInvalido: se algum valor não passa nas regras da entidade.
        """
        produto = self._obter(produto_id)
        produto.atualizar(**campos)
        return self._repositorio.salvar(produto)

    def esconder(self, produto_id: int) -> None:
        """Tira o produto do site SEM apagar do banco (reversível, ver `atualizar`).

        Raises:
            ProdutoNaoEncontrado: se o id não existe.
        """
        produto = self._obter(produto_id)
        produto.esconder()
        self._repositorio.salvar(produto)

    def trocar_imagem(self, produto_id: int, tipo: str | None, dados: bytes) -> Produto:
        """Valida e guarda a foto nova, e só então apaga a antiga.

        A ORDEM IMPORTA: primeiro grava a nova; se ela for recusada, a foto antiga
        continua intacta. Só depois de o banco apontar para a nova é que a antiga sai do disco.

        Raises:
            ProdutoNaoEncontrado: se o id não existe (conferido ANTES de olhar a foto).
            ImagemInvalida: se a foto não passa nas conferências (a API responde 400).
        """
        produto = self._obter(produto_id)
        caminho_novo = self._armazenamento.salvar(tipo, dados)
        caminho_antigo = produto.image
        produto.definir_imagem(caminho_novo)
        salvo = self._repositorio.salvar(produto)
        self._armazenamento.apagar(caminho_antigo)
        return salvo

    def _obter(self, produto_id: int) -> Produto:
        """Busca pelo id ou levanta ProdutoNaoEncontrado."""
        produto = self._repositorio.buscar_por_id(produto_id)
        if produto is None:
            raise ProdutoNaoEncontrado()
        return produto

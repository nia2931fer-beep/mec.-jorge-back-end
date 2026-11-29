"""Operações com as mensagens de contato: receber (público) e administrar (admin)."""

from __future__ import annotations

from app.core.exceptions import MensagemNaoEncontrada, MuitosEnvios
from app.core.limitador import LimitadorDeTentativas
from app.core.servicos import Servico
from app.models import Mensagem
from app.repositories import MensagemRepositorio

# Quantos envios uma mesma origem (IP) pode fazer dentro da janela do limitador (15 min).
MAXIMO_ENVIOS_POR_ORIGEM = 5


class MensagemServico:
    """Regras das mensagens de contato."""

    def __init__(self, repositorio: MensagemRepositorio, limitador: LimitadorDeTentativas) -> None:
        self._repositorio = repositorio
        self._limitador = limitador

    def enviar(
        self,
        nome: str,
        telefone: str,
        texto: str,
        origem: str,
        armadilha: str = "",
        *,
        email: str | None = None,
        servico: Servico | str | None = None,
        aceita_lembretes: bool = False,
    ) -> Mensagem | None:
        """Recebe uma mensagem do formulário do site.

        `origem` identifica quem envia (a camada HTTP passa o IP). `armadilha` é o
        campo escondido do formulário: pessoas não o veem, robôs o preenchem.

        Devolve a mensagem gravada, ou `None` se foi descartada como spam.

        Raises:
            MuitosEnvios: se esta origem já enviou o máximo permitido há pouco.
            ValorInvalido: se nome, telefone ou texto não passam nas regras da entidade.
        """
        chave = f"envio:{origem}"
        self._limitador.verificar(chave, MAXIMO_ENVIOS_POR_ORIGEM, MuitosEnvios)
        # Conta TODO envio, inclusive o de robô: quem insiste é bloqueado do mesmo jeito.
        self._limitador.registrar_falha(chave)

        if armadilha.strip():
            # Robô: finge que deu certo (para ele não "aprender") e não grava nada.
            return None

        mensagem = Mensagem(
            nome=nome,
            telefone=telefone,
            texto=texto,
            email=email,
            servico=servico,
            aceita_lembretes=aceita_lembretes,
        )
        return self._repositorio.salvar(mensagem)

    def listar(
        self, *, lida: bool | None, pagina: int, por_pagina: int
    ) -> tuple[list[Mensagem], int]:
        """Devolve (mensagens da página, total que atende ao filtro). `pagina` começa em 1."""
        mensagens = self._repositorio.listar(
            lida=lida, limite=por_pagina, deslocamento=(pagina - 1) * por_pagina
        )
        return mensagens, self._repositorio.contar(lida=lida)

    def contar_nao_lidas(self) -> int:
        """Quantas mensagens ainda não foram lidas (o selo do painel)."""
        return self._repositorio.contar(lida=False)

    def marcar_como_lida(self, mensagem_id: int) -> Mensagem:
        """Marca uma mensagem como lida.

        Raises:
            MensagemNaoEncontrada: se o id não existe.
        """
        mensagem = self._obter(mensagem_id)
        mensagem.marcar_como_lida()
        return self._repositorio.salvar(mensagem)

    def apagar(self, mensagem_id: int) -> None:
        """Apaga uma mensagem.

        Raises:
            MensagemNaoEncontrada: se o id não existe.
        """
        self._repositorio.remover(self._obter(mensagem_id))

    def _obter(self, mensagem_id: int) -> Mensagem:
        """Busca pelo id ou levanta MensagemNaoEncontrada."""
        mensagem = self._repositorio.buscar_por_id(mensagem_id)
        if mensagem is None:
            raise MensagemNaoEncontrada()
        return mensagem

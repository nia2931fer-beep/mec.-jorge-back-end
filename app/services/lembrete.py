"""Lembretes por e-mail: enviar os que venceram e cancelar a pedido do cliente."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from app.core.cancelamento import TokenDeCancelamento
from app.core.datas import agora_utc
from app.core.envio_email import EnviadorDeEmail
from app.core.exceptions import EmailNaoEnviado, LinkDeCancelamentoInvalido
from app.core.lembretes import escolher_devidos
from app.core.servicos import dados_do_servico

if TYPE_CHECKING:  # só para o editor; evita importar o banco aqui
    from app.models import Mensagem
    from app.repositories import MensagemRepositorio


@dataclass(frozen=True)
class ResultadoDoEnvio:
    """Quantos lembretes saíram e quantos falharam (serão tentados de novo amanhã)."""

    enviados: int
    falhas: int


class LembreteServico:
    """Regras dos lembretes por e-mail."""

    def __init__(
        self,
        repositorio: MensagemRepositorio,
        enviador: EnviadorDeEmail,
        cancelamento: TokenDeCancelamento,
        url_do_site: str,
        relogio: Callable[[], datetime] = agora_utc,
    ) -> None:
        self._repositorio = repositorio
        self._enviador = enviador
        self._cancelamento = cancelamento
        self._url_do_site = url_do_site
        self._relogio = relogio  # nos testes, um relógio falso "viaja no tempo"

    def enviar_vencidos(self) -> ResultadoDoEnvio:
        """Envia o lembrete de cada pedido que já passou do prazo.

        Uma falha de e-mail NÃO derruba as demais: conta como falha, o pedido
        continua sem a marca de "enviado" e é tentado de novo na próxima execução.
        """
        agora = self._relogio()
        devidos = escolher_devidos(self._repositorio.listar_para_lembretes(), agora)

        enviados = falhas = 0
        for mensagem in devidos:
            assunto, corpo = self._montar_email(mensagem)
            try:
                self._enviador.enviar(mensagem.email, assunto, corpo)
            except EmailNaoEnviado:
                falhas += 1
                continue
            mensagem.registrar_lembrete_enviado(agora)
            self._repositorio.salvar(mensagem)
            enviados += 1
        return ResultadoDoEnvio(enviados=enviados, falhas=falhas)

    def cancelar(self, token: str) -> None:
        """Desliga os lembretes do e-mail dono do token. Repetir o pedido não dá erro.

        Raises:
            LinkDeCancelamentoInvalido: se o token é falso, adulterado ou venceu.
        """
        email = self._cancelamento.validar(token)
        if email is None:
            raise LinkDeCancelamentoInvalido()
        self._repositorio.desativar_lembretes(email)

    def _montar_email(self, mensagem: Mensagem) -> tuple[str, str]:
        """Monta (assunto, corpo) do lembrete, com o link para cancelar."""
        dados = dados_do_servico(mensagem.servico)
        # Chegar aqui garante que `dados` existe e tem prazo (filtrado pela regra pura).
        meses = dados.meses_para_lembrar
        primeiro_nome = mensagem.nome.split()[0]
        data_do_pedido = mensagem.criado_em.strftime("%d/%m/%Y")
        link = f"{self._url_do_site}/cancelar-lembretes?token={self._cancelamento.emitir(mensagem.email)}"

        assunto = f"Mecânico Jorge: hora de pensar na {dados.nome}?"
        corpo = (
            f"Olá, {primeiro_nome}!\n\n"
            f"Já faz mais de {meses} meses desde o seu último pedido de {dados.nome} "
            f"na Mecânico Jorge ({data_do_pedido}).\n\n"
            f"Para manter o seu carro em dia, vale agendar uma nova visita. "
            f"É só falar com a gente: {self._url_do_site}\n\n"
            f"Não quer mais receber estes lembretes? Cancele por aqui:\n{link}\n\n"
            f"Mecânico Jorge"
        )
        return assunto, corpo

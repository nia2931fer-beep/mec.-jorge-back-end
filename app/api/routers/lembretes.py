"""Endpoints dos lembretes por e-mail.

Só há um e é PÚBLICO: o cliente que recebeu o e-mail não tem conta nem login. A
segurança vem do token assinado que vai no link (ver app/core/cancelamento.py).

Por que POST e não GET? Programas de segurança de e-mail "abrem" os links para
verificá-los. Se cancelar fosse um GET, o lembrete seria cancelado sem o cliente
querer. Por isso o link abre uma PÁGINA DO SITE, e é o clique no botão dela que
chama este POST.
"""

from fastapi import APIRouter, Depends

from app.api.dependencies import obter_lembrete_servico
from app.schemas import CancelarLembretesIn, ConfirmacaoOut
from app.services import LembreteServico

router = APIRouter(prefix="/lembretes", tags=["Lembretes"])


@router.post(
    "/cancelar",
    response_model=ConfirmacaoOut,
    summary="Cancelar lembretes por e-mail (público, com o token do link)",
    responses={400: {"description": "Link inválido ou vencido"}},
)
def cancelar_lembretes(
    dados: CancelarLembretesIn,
    servico: LembreteServico = Depends(obter_lembrete_servico),
) -> ConfirmacaoOut:
    """Desliga os lembretes do e-mail que recebeu o link."""
    servico.cancelar(dados.token)
    return ConfirmacaoOut(mensagem="Pronto! Você não receberá mais lembretes por e-mail.")

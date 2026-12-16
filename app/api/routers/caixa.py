"""Endpoints do controle de caixa (Dia 12). TODOS exigem administrador.

  GET   /caixa/situacao                     o caixa está aberto? quanto há nele? o que dá para lançar?
  POST  /caixa/movimentos                   fazer um lançamento (abertura, entrada, saída, fechamento)
  POST  /caixa/movimentos/{id}/cancelar     cancelar um lançamento (motivo obrigatório; nada é apagado)
  GET   /caixa/mes?mes=2026-12              o mês dividido em semanas, com os totais
  GET   /caixa/excel?mes=2026-12            baixa a planilha .xlsx do mês

Sem login = 401; logado como cliente = 403 (dependência `exigir_admin`). Nunca existe rota pública aqui.
"""

from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Response, status

from app.api.dependencies import exigir_admin, obter_caixa_servico
from app.core.caixa import ROTULOS, Linha, Semana, Tipo, em_reais
from app.models import Usuario
from app.schemas import (
    CancelamentoIn,
    MesOut,
    MovimentoCreate,
    MovimentoOut,
    SemanaOut,
    SituacaoOut,
    TotaisOut,
)
from app.services import CaixaServico

router = APIRouter(prefix="/caixa", tags=["Caixa"])

RESPOSTAS_ADMIN = {
    401: {"description": "Sem login"},
    403: {"description": "Não é administrador"},
}

# Tipo de arquivo do Excel (.xlsx)
TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# Dados financeiros: nunca devem ficar guardados em cache do navegador.
SEM_CACHE = {"Cache-Control": "no-store"}


# ------------------------------ tradução entidade -> JSON ------------------------------
def _movimento_out(linha: Linha) -> MovimentoOut:
    m = linha.movimento
    return MovimentoOut(
        id=m.id,
        tipo=Tipo(m.tipo),
        tipo_rotulo=ROTULOS[Tipo(m.tipo)],
        valor=em_reais(m.valor_centavos),
        descricao=m.descricao,
        dia=m.dia,
        criado_em=m.criado_em,
        usuario_nome=m.usuario_nome,
        cancelado=m.cancelado,
        cancelado_em=m.cancelado_em,
        cancelado_por=m.cancelado_por,
        motivo_cancelamento=m.motivo_cancelamento,
        saldo_apos=em_reais(linha.saldo_apos),
        esperado=em_reais(linha.esperado),
        diferenca=em_reais(linha.diferenca),
    )


def _semana_out(semana: Semana) -> SemanaOut:
    t = semana.totais
    return SemanaOut(
        numero=semana.numero,
        inicio=semana.inicio,
        fim=semana.fim,
        totais=TotaisOut(
            aberturas=em_reais(t.aberturas),
            entradas=em_reais(t.entradas),
            saidas=em_reais(t.saidas),
            fechamentos=em_reais(t.fechamentos),
            esperado=em_reais(t.esperado),
            diferenca=em_reais(t.diferenca),
            qtd_fechamentos=t.qtd_fechamentos,
        ),
        movimentos=[_movimento_out(linha) for linha in semana.linhas],
    )


# ------------------------------ rotas ------------------------------
@router.get(
    "/situacao",
    response_model=SituacaoOut,
    summary="Situação do caixa agora (admin)",
    responses=RESPOSTAS_ADMIN,
)
def ver_situacao(
    response: Response,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    caixa: CaixaServico = Depends(obter_caixa_servico),
) -> SituacaoOut:
    response.headers.update(SEM_CACHE)
    situacao = caixa.situacao()
    return SituacaoOut(
        aberto=situacao.aberto,
        saldo=em_reais(situacao.saldo_centavos),
        aberto_desde=situacao.aberto_desde,
        tipos_permitidos=caixa.tipos_permitidos(situacao),
    )


@router.post(
    "/movimentos",
    response_model=MovimentoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Fazer um lançamento no caixa (admin)",
    responses={
        **RESPOSTAS_ADMIN,
        409: {"description": "O lançamento não combina com a situação do caixa (já aberto / fechado)"},
        422: {"description": "Dados inválidos ou saída maior que o saldo"},
    },
)
def lancar(
    dados: MovimentoCreate,
    response: Response,
    admin: Annotated[Usuario, Depends(exigir_admin)],
    caixa: CaixaServico = Depends(obter_caixa_servico),
) -> MovimentoOut:
    """Abertura, entrada, saída ou fechamento. No fechamento a resposta traz esperado e diferença."""
    response.headers.update(SEM_CACHE)
    return _movimento_out(caixa.lancar(dados.tipo, dados.valor, dados.descricao, admin))


@router.post(
    "/movimentos/{movimento_id}/cancelar",
    response_model=MovimentoOut,
    summary="Cancelar um lançamento (admin)",
    responses={
        **RESPOSTAS_ADMIN,
        404: {"description": "Lançamento não encontrado"},
        409: {"description": "Já cancelado ou fora da ordem permitida"},
        422: {"description": "Motivo inválido ou saldo ficaria negativo"},
    },
)
def cancelar(
    movimento_id: int,
    dados: CancelamentoIn,
    response: Response,
    admin: Annotated[Usuario, Depends(exigir_admin)],
    caixa: CaixaServico = Depends(obter_caixa_servico),
) -> MovimentoOut:
    """O lançamento não some: fica marcado como cancelado, com quem cancelou, quando e por quê."""
    response.headers.update(SEM_CACHE)
    return _movimento_out(caixa.cancelar(movimento_id, dados.motivo, admin))


@router.get(
    "/mes",
    response_model=MesOut,
    summary="O mês em semanas, com totais (admin)",
    responses={**RESPOSTAS_ADMIN, 422: {"description": "Mês fora do formato AAAA-MM"}},
)
def ver_mes(
    response: Response,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    mes: str | None = None,
    caixa: CaixaServico = Depends(obter_caixa_servico),
) -> MesOut:
    """Sem `mes` devolve o mês atual (horário de Brasília)."""
    response.headers.update(SEM_CACHE)
    ano, numero_do_mes, semanas = caixa.montar_mes(mes)
    return MesOut(
        mes=f"{ano}-{numero_do_mes:02d}",
        titulo=caixa.titulo_do_mes(ano, numero_do_mes),
        semanas=[_semana_out(semana) for semana in semanas],
    )


@router.get(
    "/excel",
    summary="Baixar a planilha Excel do mês (admin)",
    responses={
        **RESPOSTAS_ADMIN,
        200: {"content": {TIPO_XLSX: {}}, "description": "Arquivo .xlsx"},
        422: {"description": "Mês fora do formato AAAA-MM"},
    },
)
def baixar_excel(
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    mes: str | None = None,
    caixa: CaixaServico = Depends(obter_caixa_servico),
) -> Response:
    """Uma aba de resumo + uma aba por semana. Sempre gerada na hora, com os dados atuais."""
    conteudo, nome = caixa.gerar_excel(mes)
    return Response(
        content=conteudo,
        media_type=TIPO_XLSX,
        headers={
            # attachment = o navegador baixa em vez de tentar abrir; o nome vem codificado (RFC 5987).
            "Content-Disposition": f"attachment; filename=\"{nome}\"; filename*=UTF-8''{quote(nome)}",
            **SEM_CACHE,
        },
    )

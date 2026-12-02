"""Endpoints dos serviços da oficina (página "Serviços" e tela "Saiba mais").

  GET    /services          PÚBLICO  serviços ativos (array puro)
  GET    /services/all      ADMIN    todos, inclusive os escondidos
  GET    /services/{id}     PÚBLICO  um serviço ativo (404 se escondido)
  POST   /services          ADMIN    cadastrar
  PUT    /services/{id}     ADMIN    editar (só o que for enviado); {"active": true} reativa
  DELETE /services/{id}     ADMIN    ESCONDER (não apaga do banco)

Sem login = 401; logado como cliente = 403 (dependência `exigir_admin`).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.dependencies import exigir_admin, obter_servico_da_oficina_servico
from app.models import Usuario
from app.schemas import ServicoAdminOut, ServicoCreate, ServicoOut, ServicoUpdate
from app.services import ServicoDaOficinaServico

router = APIRouter(prefix="/services", tags=["Serviços"])

RESPOSTAS_ADMIN = {
    401: {"description": "Sem login"},
    403: {"description": "Não é administrador"},
}


@router.get("", response_model=list[ServicoOut], summary="Listar serviços ativos (público)")
def listar_servicos(
    servico: ServicoDaOficinaServico = Depends(obter_servico_da_oficina_servico),
) -> list[ServicoOut]:
    """O que a página "Serviços" mostra. Array puro."""
    return [ServicoOut.model_validate(s) for s in servico.listar_publicos()]


# "/all" ANTES de "/{servico_id}": senão o FastAPI tentaria ler "all" como número (422).
@router.get(
    "/all",
    response_model=list[ServicoAdminOut],
    summary="Listar todos os serviços, inclusive escondidos (admin)",
    responses=RESPOSTAS_ADMIN,
)
def listar_todos_os_servicos(
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: ServicoDaOficinaServico = Depends(obter_servico_da_oficina_servico),
) -> list[ServicoAdminOut]:
    return [ServicoAdminOut.model_validate(s) for s in servico.listar_todos()]


@router.get(
    "/{servico_id}",
    response_model=ServicoOut,
    summary="Ver um serviço (público)",
    responses={404: {"description": "Serviço não encontrado (ou escondido)"}},
)
def ver_servico(
    servico_id: int,
    servico: ServicoDaOficinaServico = Depends(obter_servico_da_oficina_servico),
) -> ServicoOut:
    """Os dados da tela "Saiba mais": título, descrição e como o serviço é feito."""
    return ServicoOut.model_validate(servico.obter_publico(servico_id))


@router.post(
    "",
    response_model=ServicoAdminOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar serviço (admin)",
    responses={**RESPOSTAS_ADMIN, 422: {"description": "Dados inválidos"}},
)
def criar_servico(
    dados: ServicoCreate,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: ServicoDaOficinaServico = Depends(obter_servico_da_oficina_servico),
) -> ServicoAdminOut:
    return ServicoAdminOut.model_validate(servico.criar(dados.model_dump()))


@router.put(
    "/{servico_id}",
    response_model=ServicoAdminOut,
    summary="Editar serviço (admin)",
    responses={**RESPOSTAS_ADMIN, 404: {"description": "Serviço não encontrado"}, 422: {"description": "Dados inválidos"}},
)
def editar_servico(
    servico_id: int,
    dados: ServicoUpdate,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: ServicoDaOficinaServico = Depends(obter_servico_da_oficina_servico),
) -> ServicoAdminOut:
    """Altera só o que foi enviado (exclude_unset separa "não enviei" de "enviei vazio")."""
    atualizado = servico.atualizar(servico_id, dados.model_dump(exclude_unset=True))
    return ServicoAdminOut.model_validate(atualizado)


@router.delete(
    "/{servico_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Esconder serviço (admin)",
    responses={**RESPOSTAS_ADMIN, 404: {"description": "Serviço não encontrado"}},
)
def esconder_servico(
    servico_id: int,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: ServicoDaOficinaServico = Depends(obter_servico_da_oficina_servico),
) -> None:
    """Esconde em vez de apagar: dá para voltar com PUT {"active": true}."""
    servico.esconder(servico_id)

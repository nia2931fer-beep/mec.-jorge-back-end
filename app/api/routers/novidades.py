"""Endpoints das novidades e lançamentos.

  GET    /news              LOGADO  novidades publicadas (?kind=lancamento&pagina=1), mais novas primeiro
  GET    /news/all          ADMIN   todas, inclusive escondidas e agendadas
  GET    /news/{id}         LOGADO  uma novidade publicada (404 se escondida ou agendada)
  POST   /news              ADMIN   cadastrar
  PUT    /news/{id}         ADMIN   editar (só o que for enviado); {"active": true} reativa
  DELETE /news/{id}         ADMIN   ESCONDER (não apaga do banco)
  POST   /news/{id}/image   ADMIN   enviar a foto (campo de formulário "file")

DIFERENÇA para produtos e serviços: aqui a LEITURA também exige login
(`obter_usuario_logado`: sem login = 401). A escrita exige administrador
(`exigir_admin`: sem login = 401, cliente comum = 403).
"""

from typing import Annotated, TypeVar

from fastapi import APIRouter, Depends, File, Query, UploadFile, status

from app.api.dependencies import exigir_admin, exigir_origem_confiavel, obter_novidade_servico, obter_usuario_logado
from app.core.imagens import TAMANHO_MAXIMO_BYTES
from app.models import Novidade, Usuario
from app.schemas import NovidadeAdminOut, NovidadeCreate, NovidadeOut, NovidadeUpdate
from app.services import NovidadeServico

router = APIRouter(prefix="/news", tags=["Novidades"])

Saida = TypeVar("Saida", NovidadeOut, NovidadeAdminOut)

RESPOSTAS_LOGADO = {401: {"description": "Sem login"}}
RESPOSTAS_ADMIN = {
    401: {"description": "Sem login"},
    403: {"description": "Não é administrador"},
}


def _saida(novidade: Novidade, servico: NovidadeServico, esquema: type[Saida]) -> Saida:
    """Converte a novidade do banco no JSON, trocando o caminho da foto pela URL completa."""
    saida = esquema.model_validate(novidade)
    return saida.model_copy(update={"image": servico.url_da_imagem(novidade.image)})


@router.get(
    "",
    response_model=list[NovidadeOut],
    summary="Listar novidades publicadas (usuário logado)",
    responses=RESPOSTAS_LOGADO,
)
def listar_novidades(
    _usuario: Annotated[Usuario, Depends(obter_usuario_logado)],  # qualquer logado; sem login = 401
    tipo: Annotated[str | None, Query(alias="kind", max_length=20)] = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    servico: NovidadeServico = Depends(obter_novidade_servico),
) -> list[NovidadeOut]:
    """Só o que já foi publicado, das mais novas para as mais antigas, 20 por página."""
    return [_saida(n, servico, NovidadeOut) for n in servico.listar_publicadas(tipo, pagina)]


# "/all" ANTES de "/{novidade_id}": senão o FastAPI tentaria ler "all" como número (422).
@router.get(
    "/all",
    response_model=list[NovidadeAdminOut],
    summary="Listar todas, inclusive escondidas e agendadas (admin)",
    responses=RESPOSTAS_ADMIN,
)
def listar_todas_as_novidades(
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: NovidadeServico = Depends(obter_novidade_servico),
) -> list[NovidadeAdminOut]:
    return [_saida(n, servico, NovidadeAdminOut) for n in servico.listar_todas()]


@router.get(
    "/{novidade_id}",
    response_model=NovidadeOut,
    summary="Ver uma novidade (usuário logado)",
    responses={**RESPOSTAS_LOGADO, 404: {"description": "Novidade não encontrada (ou escondida/agendada)"}},
)
def ver_novidade(
    novidade_id: int,
    _usuario: Annotated[Usuario, Depends(obter_usuario_logado)],
    servico: NovidadeServico = Depends(obter_novidade_servico),
) -> NovidadeOut:
    return _saida(servico.obter_publicada(novidade_id), servico, NovidadeOut)


@router.post(
    "",
    response_model=NovidadeAdminOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar novidade (admin)",
    responses={**RESPOSTAS_ADMIN, 422: {"description": "Dados inválidos"}},
)
def criar_novidade(
    dados: NovidadeCreate,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: NovidadeServico = Depends(obter_novidade_servico),
) -> NovidadeAdminOut:
    """Cria SEM foto. A foto vai depois, em POST /news/{id}/image."""
    return _saida(servico.criar(dados.model_dump()), servico, NovidadeAdminOut)


@router.put(
    "/{novidade_id}",
    response_model=NovidadeAdminOut,
    summary="Editar novidade (admin)",
    responses={**RESPOSTAS_ADMIN, 404: {"description": "Novidade não encontrada"}, 422: {"description": "Dados inválidos"}},
)
def editar_novidade(
    novidade_id: int,
    dados: NovidadeUpdate,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: NovidadeServico = Depends(obter_novidade_servico),
) -> NovidadeAdminOut:
    """Altera só o que foi enviado (exclude_unset separa "não enviei" de "enviei vazio")."""
    novidade = servico.atualizar(novidade_id, dados.model_dump(exclude_unset=True))
    return _saida(novidade, servico, NovidadeAdminOut)


@router.delete(
    "/{novidade_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Esconder novidade (admin)",
    responses={**RESPOSTAS_ADMIN, 404: {"description": "Novidade não encontrada"}},
)
def esconder_novidade(
    novidade_id: int,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: NovidadeServico = Depends(obter_novidade_servico),
) -> None:
    """Esconde em vez de apagar: dá para voltar com PUT {"active": true}."""
    servico.esconder(novidade_id)


@router.post(
    "/{novidade_id}/image",
    response_model=NovidadeAdminOut,
    summary="Enviar a foto da novidade (admin)",
    responses={
        **RESPOSTAS_ADMIN,
        400: {"description": "Foto inválida (tipo, tamanho ou conteúdo)"},
        404: {"description": "Novidade não encontrada"},
    },
)
def enviar_foto(
    novidade_id: int,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    _origem: Annotated[None, Depends(exigir_origem_confiavel)],
    file: Annotated[UploadFile, File(description="JPG, PNG ou WebP, até 2 MB")],
    servico: NovidadeServico = Depends(obter_novidade_servico),
) -> NovidadeAdminOut:
    """Recebe a foto (multipart, campo "file"), valida, guarda e troca a antiga."""
    # Lê no máximo 2 MB + 1 byte: basta para perceber que passou do limite, sem carregar um arquivo gigante.
    dados = file.file.read(TAMANHO_MAXIMO_BYTES + 1)
    novidade = servico.trocar_imagem(novidade_id, file.content_type, dados)
    return _saida(novidade, servico, NovidadeAdminOut)

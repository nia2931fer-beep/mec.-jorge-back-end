"""Endpoints do catálogo de produtos.

  GET    /products              PÚBLICO  produtos ativos (array puro, o que o site lê)
  GET    /products/all          ADMIN    todos, inclusive os escondidos
  GET    /products/{id}         PÚBLICO  um produto ativo (página de detalhe; 404 se escondido)
  POST   /products              ADMIN    cadastrar
  PUT    /products/{id}         ADMIN    editar (só o que for enviado); {"active": true} reativa
  DELETE /products/{id}         ADMIN    ESCONDER (não apaga do banco)
  POST   /products/{id}/image   ADMIN    enviar a foto (campo de formulário "file")

As rotas de admin usam `exigir_admin`: sem login = 401, logado como cliente = 403.
Como essa dependência é resolvida ANTES do corpo da requisição, quem não está logado
recebe 401 mesmo enviando dados inválidos.
"""

from typing import Annotated, TypeVar

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.api.dependencies import exigir_admin, exigir_origem_confiavel, obter_produto_servico
from app.core.imagens import TAMANHO_MAXIMO_BYTES
from app.models import Produto, Usuario
from app.schemas import ProdutoAdminOut, ProdutoCreate, ProdutoOut, ProdutoUpdate
from app.services import ProdutoServico

router = APIRouter(prefix="/products", tags=["Produtos"])

Saida = TypeVar("Saida", ProdutoOut, ProdutoAdminOut)

RESPOSTAS_ADMIN = {
    401: {"description": "Sem login"},
    403: {"description": "Não é administrador"},
}


def _saida(produto: Produto, servico: ProdutoServico, esquema: type[Saida]) -> Saida:
    """Converte o produto do banco no JSON de resposta, trocando o caminho da foto pela URL completa."""
    saida = esquema.model_validate(produto)
    return saida.model_copy(update={"image": servico.url_da_imagem(produto.image)})


@router.get("", response_model=list[ProdutoOut], summary="Listar produtos ativos (público)")
def listar_produtos(servico: ProdutoServico = Depends(obter_produto_servico)) -> list[ProdutoOut]:
    """O que o site mostra. A resposta é um ARRAY PURO: qualquer outro formato quebra o front."""
    return [_saida(p, servico, ProdutoOut) for p in servico.listar_publicos()]


# "/all" é declarada ANTES de "/{produto_id}" (a rota GET de um produto só), veja abaixo.
@router.get(
    "/all",
    response_model=list[ProdutoAdminOut],
    summary="Listar todos os produtos, inclusive escondidos (admin)",
    responses=RESPOSTAS_ADMIN,
)
def listar_todos_os_produtos(
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: ProdutoServico = Depends(obter_produto_servico),
) -> list[ProdutoAdminOut]:
    """O painel precisa ver os escondidos para poder reativá-los."""
    return [_saida(p, servico, ProdutoAdminOut) for p in servico.listar_todos()]


# ATENÇÃO À ORDEM: "/all" vem ANTES de "/{produto_id}". Se fosse depois, o FastAPI
# tentaria ler "all" como um id inteiro e responderia 422.
@router.get(
    "/{produto_id}",
    response_model=ProdutoOut,
    summary="Ver um produto (público)",
    responses={404: {"description": "Produto não encontrado (ou escondido)"}},
)
def ver_produto(
    produto_id: int,
    servico: ProdutoServico = Depends(obter_produto_servico),
) -> ProdutoOut:
    """Os dados da página de detalhe: foto, descrição, marca e categoria."""
    return _saida(servico.obter_publico(produto_id), servico, ProdutoOut)


@router.post(
    "",
    response_model=ProdutoAdminOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar produto (admin)",
    responses={**RESPOSTAS_ADMIN, 422: {"description": "Dados inválidos"}},
)
def criar_produto(
    dados: ProdutoCreate,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: ProdutoServico = Depends(obter_produto_servico),
) -> ProdutoAdminOut:
    """Cria o produto SEM foto (image vazio). A foto vai depois, em POST /products/{id}/image."""
    return _saida(servico.criar(dados.model_dump()), servico, ProdutoAdminOut)


@router.put(
    "/{produto_id}",
    response_model=ProdutoAdminOut,
    summary="Editar produto (admin)",
    responses={**RESPOSTAS_ADMIN, 404: {"description": "Produto não encontrado"}, 422: {"description": "Dados inválidos"}},
)
def editar_produto(
    produto_id: int,
    dados: ProdutoUpdate,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: ProdutoServico = Depends(obter_produto_servico),
) -> ProdutoAdminOut:
    """Altera só o que foi enviado. exclude_unset separa "não enviei" de "enviei vazio"."""
    produto = servico.atualizar(produto_id, dados.model_dump(exclude_unset=True))
    return _saida(produto, servico, ProdutoAdminOut)


@router.delete(
    "/{produto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Esconder produto (admin)",
    responses={**RESPOSTAS_ADMIN, 404: {"description": "Produto não encontrado"}},
)
def esconder_produto(
    produto_id: int,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    servico: ProdutoServico = Depends(obter_produto_servico),
) -> None:
    """Esconde em vez de apagar: dá para voltar com PUT {"active": true}."""
    servico.esconder(produto_id)


@router.post(
    "/{produto_id}/image",
    response_model=ProdutoAdminOut,
    summary="Enviar a foto do produto (admin)",
    responses={
        **RESPOSTAS_ADMIN,
        400: {"description": "Foto inválida (tipo, tamanho ou conteúdo)"},
        404: {"description": "Produto não encontrado"},
    },
)
def enviar_foto(
    produto_id: int,
    _admin: Annotated[Usuario, Depends(exigir_admin)],
    _origem: Annotated[None, Depends(exigir_origem_confiavel)],
    file: Annotated[UploadFile, File(description="JPG, PNG ou WebP, até 2 MB")],
    servico: ProdutoServico = Depends(obter_produto_servico),
) -> ProdutoAdminOut:
    """Recebe a foto (multipart/form-data, campo "file"), valida, guarda e troca a antiga."""
    # Lê no máximo 2 MB + 1 byte: o "+1" basta para o serviço perceber que passou do limite,
    # sem nunca carregar na memória um arquivo gigante enviado por engano (ou de propósito).
    dados = file.file.read(TAMANHO_MAXIMO_BYTES + 1)
    produto = servico.trocar_imagem(produto_id, file.content_type, dados)
    return _saida(produto, servico, ProdutoAdminOut)

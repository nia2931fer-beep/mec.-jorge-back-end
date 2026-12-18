"""Ponto de entrada: cria o app, registra as rotas e traduz erros em HTTP."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routers import admin, autenticacao, caixa, instagram, lembretes, mensagens, novidades, produtos, servicos, usuarios
from app.core.config import obter_configuracao
from app.core.imagens import SUBPASTA_NOVIDADES, SUBPASTA_PRODUTOS
from app.core.exceptions import (
    AcessoNegado,
    ConflitoDeEstado,
    EmailJaCadastrado,
    ErroDeDominio,
    MuitasTentativas,
    NaoAutorizado,
    RecursoNaoEncontrado,
    RegraDeNegocioViolada,
)
from app.db.database import criar_tabelas

# Cada família de erro de domínio corresponde a um código HTTP. A ordem
# importa: vale o primeiro tipo que casar, do mais específico ao mais geral.
STATUS_POR_ERRO: tuple[tuple[type[ErroDeDominio], int], ...] = (
    (RecursoNaoEncontrado, 404),
    (EmailJaCadastrado, 409),
    (ConflitoDeEstado, 409),
    (NaoAutorizado, 401),
    (AcessoNegado, 403),
    (MuitasTentativas, 429),
    (RegraDeNegocioViolada, 422),
    (ErroDeDominio, 400),
)

# Confere a configuração inteira AGORA: se faltar SECRET_KEY, por exemplo, a API
# nem sobe e a mensagem diz o que fazer (melhor do que falhar no primeiro login).
config = obter_configuracao()
config.validar()

# A pasta das fotos precisa EXISTIR quando o StaticFiles (abaixo) é criado; por isso
# ela é criada aqui, na importação, e não só na hora do primeiro envio de foto.
PASTA_DE_FOTOS = config.pasta_de_uploads / SUBPASTA_PRODUTOS
PASTA_DE_FOTOS.mkdir(parents=True, exist_ok=True)
(config.pasta_de_uploads / SUBPASTA_NOVIDADES).mkdir(parents=True, exist_ok=True)

# Nomes dos campos como a pessoa os entende, usados nas mensagens de erro 422.
# (O JSON dos produtos usa nomes em inglês, que o front já lê; a mensagem fala português.)
ROTULOS_DE_CAMPO = {
    "name": "nome",
    "brand": "marca",
    "category": "categoria",
    "section": "seção",
    "description": "descrição",
    "active": "ativo",
    "title": "título",
    "details": "detalhes",
    "icon": "ícone",
    "summary": "resumo",
    "body": "texto",
    "kind": "tipo",
    "email": "e-mail",
    "senha": "senha",
    "senha_atual": "senha atual",
    "senhaAtual": "senha atual",
    "senha_nova": "nova senha",
    "senhaNova": "nova senha",
    "nome": "nome",
    "published_at": "data de publicação",
    "publishedAt": "data de publicação",
    "file": "foto",
    "valor": "valor",
    "tipo": "tipo",
    "descricao": "descrição",
    "motivo": "motivo",
    "mes": "mês",
}


@asynccontextmanager
async def ciclo_de_vida(_app: FastAPI) -> AsyncIterator[None]:
    """Prepara o banco na subida da aplicação: cria as tabelas que faltam."""
    criar_tabelas()
    yield


app = FastAPI(
    title="Todo List API",
    description="Backend do ToDo List — curso Desenvolvedor Full Stack (SENAC).",
    version="0.14.0",
    lifespan=ciclo_de_vida,
)

# CORS: diz ao navegador quais sites podem chamar esta API. Com login por cookie
# é obrigatório listar os sites (nunca "*") e ligar allow_credentials.
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(config.origens),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(ErroDeDominio)
async def tratar_erro_de_dominio(
    _request: Request, excecao: ErroDeDominio
) -> JSONResponse:
    """Converte qualquer erro de domínio na resposta HTTP correspondente.

    Um único tratador atende a hierarquia inteira de exceções — é polimorfismo
    aplicado ao tratamento de erro. As rotas não precisam conhecer códigos de
    status de negócio e o domínio não precisa conhecer HTTP.
    """
    codigo = next(
        (codigo for tipo, codigo in STATUS_POR_ERRO if isinstance(excecao, tipo)), 400
    )
    return JSONResponse(status_code=codigo, content={"detail": excecao.mensagem})


def _mensagem_de_validacao(erro: dict[str, Any]) -> tuple[str, str]:
    """Traduz um erro do Pydantic em (campo, mensagem em português)."""
    campo = str(erro["loc"][-1]) if erro.get("loc") else "dados"
    rotulo = ROTULOS_DE_CAMPO.get(campo, campo)  # "name" -> "nome", só na frase
    tipo = erro.get("type", "")
    ctx = erro.get("ctx", {})
    mensagens = {
        "missing": f"O campo '{rotulo}' é obrigatório.",
        "string_too_short": f"O campo '{rotulo}' precisa ter pelo menos "
        f"{ctx.get('min_length')} caractere(s).",
        "string_too_long": f"O campo '{rotulo}' pode ter no máximo "
        f"{ctx.get('max_length')} caracteres.",
        "enum": f"Valor inválido em '{rotulo}'. Valores aceitos: "
        f"{str(ctx.get('expected', '')).replace(' or ', ' ou ')}.",
        "date_parsing": f"Data inválida em '{rotulo}'. Use o formato AAAA-MM-DD.",
        "date_from_datetime_parsing": f"Data inválida em '{rotulo}'. Use o formato AAAA-MM-DD.",
        "int_parsing": f"O campo '{rotulo}' precisa ser um número inteiro.",
        "greater_than_equal": f"O campo '{rotulo}' precisa ser no mínimo {ctx.get('ge')}.",
        "less_than_equal": f"O campo '{rotulo}' pode ser no máximo {ctx.get('le')}.",
        "decimal_max_places": f"O campo '{rotulo}' aceita no máximo 2 casas decimais (centavos).",
        "decimal_max_digits": f"O campo '{rotulo}' está grande demais.",
        "decimal_parsing": f"O campo '{rotulo}' precisa ser um número, por exemplo 100 ou 100,50.",
        "decimal_type": f"O campo '{rotulo}' precisa ser um número.",
        "json_invalid": "O corpo da requisição não é um JSON válido.",
    }
    if tipo == "value_error":
        if campo == "email":
            return campo, "E-mail inválido."
        # Mensagens dos nossos próprios validadores já estão em português.
        return campo, str(erro.get("msg", "")).removeprefix("Value error, ")
    return campo, mensagens.get(tipo, f"Valor inválido em '{rotulo}'.")


@app.exception_handler(RequestValidationError)
async def tratar_erro_de_validacao(
    _request: Request, excecao: RequestValidationError
) -> JSONResponse:
    """Traduz erros de validação do Pydantic em respostas HTTP 422. """
    erros = [
        {"campo": campo, "mensagem": mensagem}
        for campo, mensagem in map(_mensagem_de_validacao, excecao.errors())
    ]
    return JSONResponse(
        status_code=422,
        content={"detail": erros[0]["mensagem"] if erros else "Dados inválidos.", "erros": erros},
    )


app.include_router(usuarios.router)
app.include_router(autenticacao.router)
app.include_router(admin.router)
app.include_router(mensagens.router)
app.include_router(lembretes.router)
app.include_router(produtos.router)
app.include_router(servicos.router)
app.include_router(novidades.router)
app.include_router(caixa.router)
app.include_router(instagram.router)

# Serve as fotos: GET /uploads/products/arquivo.jpg devolve o arquivo da pasta.
# Fica DEPOIS dos routers e sem login: são fotos de catálogo, públicas por natureza.
app.mount("/uploads", StaticFiles(directory=config.pasta_de_uploads), name="uploads")


@app.get("/", tags=["Status"], summary="Verificar se a API está no ar")
def raiz() -> dict[str, str]:
    """Confirma que a API está no ar e indica onde está a documentação."""
    return {"mensagem": "Todo List API no ar", "documentacao": "/docs"}

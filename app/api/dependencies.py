"""Provedores de dependência: montam os objetos que as rotas usam.

Concentrar a montagem aqui tem um efeito prático: a rota declara que precisa
de um `UsuarioServico` e não sabe quantas peças existem por trás dele. Se
amanhã o serviço passar a receber um colaborador novo, muda este módulo — e
nenhuma rota.
"""

from typing import Annotated

from fastapi import Cookie, Depends, Request
from sqlalchemy.orm import Session

from app.core.cancelamento import TokenDeCancelamento
from app.core.config import obter_configuracao
from app.core.exceptions import AcessoNegado
from app.core.imagens import SUBPASTA_NOVIDADES, ArmazenamentoDeImagens
from app.core.envio_email import EnviadorDeEmail, criar_enviador
from app.core.limitador import LimitadorDeTentativas
from app.core.security import HashBcrypt, HashDeSenha
from app.core.tokens import EmissorDeToken, TokenJWT
from app.db.database import obter_sessao
from app.models import Usuario
from app.repositories import (
    MensagemRepositorio,
    NovidadeRepositorio,
    ProdutoRepositorio,
    TokenRedefinicaoSenhaRepositorio,
    ServicoDaOficinaRepositorio,
    UsuarioRepositorio,
)
from app.services import (
    AutenticacaoServico,
    LembreteServico,
    MensagemServico,
    NovidadeServico,
    ProdutoServico,
    RecuperacaoSenhaServico,
    ServicoDaOficinaServico,
    UsuarioServico,
)

# Nome do cookie que guarda o token de login.
NOME_COOKIE_SESSAO = "sessao"

# UMA instância para o processo inteiro: o limitador precisa lembrar das falhas
# entre uma requisição e outra (os outros objetos são recriados a cada requisição).
_limitador = LimitadorDeTentativas()
# Outro limitador, só para os envios de contato: assim mandar mensagens
# não gasta a cota de tentativas de login (e vice-versa).
_limitador_mensagens = LimitadorDeTentativas()


# Terceiro limitador: só para a senha atual digitada em "Minha conta" (Dia 11).
_limitador_conta = LimitadorDeTentativas()

# Limitador separado para solicitação e confirmação de redefinição de senha.
_limitador_redefinicao = LimitadorDeTentativas()


def obter_limitador_redefinicao() -> LimitadorDeTentativas:
    """Limitador das rotas públicas de redefinição (substituível nos testes)."""
    return _limitador_redefinicao


def obter_enviador_de_email_recuperacao() -> EnviadorDeEmail:
    """Exige provedor real para nunca imprimir links de redefinição no console."""
    return criar_enviador(obter_configuracao(), permitir_console=False)


def obter_limitador_conta() -> LimitadorDeTentativas:
    """Limitador de erros da senha atual ao editar a conta (substituível nos testes)."""
    return _limitador_conta


def obter_hasher() -> HashDeSenha:
    """Implementação de hash usada pela aplicação.

    Declarada como dependência — e não instanciada direto no serviço — para
    poder ser substituída nos testes por uma implementação instantânea.
    """
    return HashBcrypt()


def obter_limitador() -> LimitadorDeTentativas:
    """Limitador de tentativas de login (substituível nos testes)."""
    return _limitador


def obter_limitador_mensagens() -> LimitadorDeTentativas:
    """Limitador de envios do formulário de contato (substituível nos testes)."""
    return _limitador_mensagens


def exigir_origem_confiavel(request: Request) -> None:
    """Bloqueia uploads de imagem iniciados por uma origem não autorizada."""
    origem = request.headers.get("origin")
    if origem not in obter_configuracao().origens:
        raise AcessoNegado("A origem desta solicitação não é autorizada.")


def obter_emissor_de_token() -> EmissorDeToken:
    """Emissor do token de sessão, com a chave e a validade vindas do .env."""
    config = obter_configuracao()
    return TokenJWT(config.chave_secreta, config.token_horas)


def obter_usuario_servico(
    sessao: Session = Depends(obter_sessao),
    hasher: HashDeSenha = Depends(obter_hasher),
    limitador: LimitadorDeTentativas = Depends(obter_limitador_conta),
) -> UsuarioServico:
    """Serviço de usuários, com repositório, hasher e limitador já injetados."""
    return UsuarioServico(UsuarioRepositorio(sessao), hasher, limitador)


def obter_autenticacao_servico(
    sessao: Session = Depends(obter_sessao),
    hasher: HashDeSenha = Depends(obter_hasher),
    emissor: EmissorDeToken = Depends(obter_emissor_de_token),
    limitador: LimitadorDeTentativas = Depends(obter_limitador),
) -> AutenticacaoServico:
    """Serviço de autenticação, com todos os colaboradores injetados."""
    return AutenticacaoServico(UsuarioRepositorio(sessao), hasher, emissor, limitador)


def obter_recuperacao_senha_servico(
    sessao: Session = Depends(obter_sessao),
    hasher: HashDeSenha = Depends(obter_hasher),
    enviador: EnviadorDeEmail = Depends(obter_enviador_de_email_recuperacao),
    limitador: LimitadorDeTentativas = Depends(obter_limitador_redefinicao),
) -> RecuperacaoSenhaServico:
    """Monta o serviço de redefinição com banco, e-mail e configuração."""
    config = obter_configuracao()
    return RecuperacaoSenhaServico(
        UsuarioRepositorio(sessao),
        TokenRedefinicaoSenhaRepositorio(sessao),
        hasher,
        enviador,
        limitador,
        config.url_do_frontend,
        config.redefinicao_expira_minutos,
    )


def obter_mensagem_servico(
    sessao: Session = Depends(obter_sessao),
    limitador: LimitadorDeTentativas = Depends(obter_limitador_mensagens),
) -> MensagemServico:
    """Serviço de mensagens de contato, com repositório e limitador injetados."""
    return MensagemServico(MensagemRepositorio(sessao), limitador)


def obter_lembrete_servico(sessao: Session = Depends(obter_sessao)) -> LembreteServico:
    """Serviço de lembretes, com repositório, enviador de e-mail e token de cancelamento."""
    config = obter_configuracao()
    return LembreteServico(
        MensagemRepositorio(sessao),
        criar_enviador(config),
        TokenDeCancelamento(config.chave_secreta),
        config.url_do_site,
    )


def obter_armazenamento() -> ArmazenamentoDeImagens:
    """Guardião das fotos dos produtos (pasta e endereço vêm do .env; substituível nos testes)."""
    config = obter_configuracao()
    return ArmazenamentoDeImagens(config.pasta_de_uploads, config.url_da_api)


def obter_produto_servico(
    sessao: Session = Depends(obter_sessao),
    armazenamento: ArmazenamentoDeImagens = Depends(obter_armazenamento),
) -> ProdutoServico:
    """Serviço de produtos, com repositório e armazenamento de fotos injetados."""
    return ProdutoServico(ProdutoRepositorio(sessao), armazenamento)


def obter_novidade_servico(sessao: Session = Depends(obter_sessao)) -> NovidadeServico:
    """Serviço de novidades: o MESMO guardião de fotos, só que na subpasta "news"."""
    config = obter_configuracao()
    armazenamento = ArmazenamentoDeImagens(
        config.pasta_de_uploads, config.url_da_api, SUBPASTA_NOVIDADES
    )
    return NovidadeServico(NovidadeRepositorio(sessao), armazenamento)


def obter_servico_da_oficina_servico(
    sessao: Session = Depends(obter_sessao),
) -> ServicoDaOficinaServico:
    """Serviço dos serviços da oficina (página "Serviços" e "Saiba mais")."""
    return ServicoDaOficinaServico(ServicoDaOficinaRepositorio(sessao))


def obter_usuario_logado(
    token: Annotated[str | None, Cookie(alias=NOME_COOKIE_SESSAO)] = None,
    servico: AutenticacaoServico = Depends(obter_autenticacao_servico),
) -> Usuario:
    """Quem está logado, a partir do cookie de sessão. Sem login válido = 401.

    Use nas rotas que exigem login:  usuario: Annotated[Usuario, Depends(obter_usuario_logado)]
    """
    return servico.usuario_da_sessao(token)


def exigir_admin(usuario: Usuario = Depends(obter_usuario_logado)) -> Usuario:
    """Só deixa passar administrador. Sem login = 401; logado sem ser admin = 403.

    Use nas rotas do painel:  usuario: Annotated[Usuario, Depends(exigir_admin)]
    """
    if not usuario.eh_admin:
        raise AcessoNegado()
    return usuario

"""Exceções de domínio.

O domínio nunca levanta HTTPException: ele levanta as exceções deste arquivo e o
`main.py` as traduz em código de status (tabela STATUS_POR_ERRO).
"""


class ErroDeDominio(Exception):
    """Classe base de todo erro previsto de negócio."""

    mensagem = "Não foi possível concluir a operação."

    def __init__(self, mensagem: str | None = None) -> None:
        self.mensagem = mensagem or type(self).mensagem
        super().__init__(self.mensagem)


# ---------------------------------------------------------------------
# Recurso inexistente — a camada HTTP traduz esta família em 404
# ---------------------------------------------------------------------
class RecursoNaoEncontrado(ErroDeDominio):
    """Pediram um registro que não existe."""

    mensagem = "Recurso não encontrado."


class UsuarioNaoEncontrado(RecursoNaoEncontrado):
    mensagem = "Usuário não encontrado."


class MensagemNaoEncontrada(RecursoNaoEncontrado):
    mensagem = "Mensagem não encontrada."


class ProdutoNaoEncontrado(RecursoNaoEncontrado):
    mensagem = "Produto não encontrado."


class ServicoNaoEncontrado(RecursoNaoEncontrado):
    mensagem = "Serviço não encontrado."


class NovidadeNaoEncontrada(RecursoNaoEncontrado):
    mensagem = "Novidade não encontrada."


# ---------------------------------------------------------------------
# Regra de negócio violada — a camada HTTP traduz esta família em 422
# ---------------------------------------------------------------------
class RegraDeNegocioViolada(ErroDeDominio):
    """A operação é compreensível, mas contraria uma regra do negócio."""

    mensagem = "Operação recusada por uma regra de negócio."


class ValorInvalido(RegraDeNegocioViolada):
    """Valor fora do conjunto aceito por um campo do domínio."""

    mensagem = "Valor inválido para o campo."


# ---------------------------------------------------------------------
# Conflito — a camada HTTP traduz em 409
# ---------------------------------------------------------------------
class SenhaAtualIncorreta(RegraDeNegocioViolada):
    """A senha atual informada para confirmar uma mudança de conta não confere (422).

    NÃO é 401 de propósito: a pessoa continua logada, ela só errou a senha DESTE formulário.
    Um 401 faria o site achar que a sessão acabou.
    """

    mensagem = "A senha atual está incorreta."


class EmailJaCadastrado(ErroDeDominio):
    """RN-01: um e-mail não pode ser usado por dois usuários.

    A mensagem é a mesma que o front-end já exibe hoje no cadastro.
    """

    mensagem = "Já existe uma conta com este e-mail."


# ---------------------------------------------------------------------
# Não autenticado — a camada HTTP traduz esta família em 401
# ---------------------------------------------------------------------
class NaoAutorizado(ErroDeDominio):
    """A pessoa não provou quem é (sem login, ou login que não vale)."""

    mensagem = "Você precisa entrar na sua conta."


class CredenciaisInvalidas(NaoAutorizado):
    """E-mail ou senha não conferem.

    A mensagem é a MESMA para e-mail inexistente e para senha errada: dizer qual
    dos dois falhou ensinaria um atacante a descobrir quais e-mails têm conta.
    """

    mensagem = "E-mail ou senha incorretos."


class SessaoInvalida(NaoAutorizado):
    """O cookie de sessão está ausente, vencido, adulterado ou de um usuário que não existe mais."""

    mensagem = "Sua sessão expirou ou é inválida. Entre novamente."


# ---------------------------------------------------------------------
# Sem permissão — a camada HTTP traduz em 403
# ---------------------------------------------------------------------
class AcessoNegado(ErroDeDominio):
    """A pessoa está logada, mas o papel dela não permite esta operação."""

    mensagem = "Sua conta não tem permissão para acessar esta página."


# ---------------------------------------------------------------------
# Excesso de tentativas — a camada HTTP traduz em 429
# ---------------------------------------------------------------------
class MuitasTentativas(ErroDeDominio):
    """Tentativas de login demais em pouco tempo."""

    mensagem = "Muitas tentativas seguidas. Aguarde alguns minutos e tente de novo."


class MuitosEnvios(MuitasTentativas):
    """Mensagens de contato demais em pouco tempo (também vira 429, pois é filha de MuitasTentativas)."""

    mensagem = "Você enviou muitas mensagens em pouco tempo. Aguarde alguns minutos e tente de novo."


# ---------------------------------------------------------------------
# Lembretes por e-mail (Dia 6)
# ---------------------------------------------------------------------
class LinkDeCancelamentoInvalido(ErroDeDominio):
    """O link de cancelar lembretes está adulterado ou venceu (vira 400, a família geral)."""

    mensagem = "Este link de cancelamento é inválido ou expirou."


class EmailNaoEnviado(ErroDeDominio):
    """O provedor de e-mail recusou ou não respondeu. Quem envia lembretes tenta de novo no dia seguinte."""

    mensagem = "Não foi possível enviar o e-mail."


# ---------------------------------------------------------------------
# Produtos (Dia 7)
# ---------------------------------------------------------------------
class ImagemInvalida(ErroDeDominio):
    """A foto enviada não serve: tipo errado, corrompida ou grande demais.

    Não está na tabela STATUS_POR_ERRO de propósito: cai na família geral
    (ErroDeDominio) e vira 400, que é o código que o plano de produtos pede.
    """

    mensagem = "Arquivo de imagem inválido."


# ---------------------------------------------------------------------
# Controle de caixa (Dia 12)
# ---------------------------------------------------------------------
class MovimentoNaoEncontrado(RecursoNaoEncontrado):
    mensagem = "Lançamento de caixa não encontrado."


class ConflitoDeEstado(ErroDeDominio):
    """O pedido é válido, mas não combina com o ESTADO atual (a camada HTTP traduz em 409).

    Exemplo: pedir "abertura de caixa" quando o caixa já está aberto.
    """

    mensagem = "Esta operação não combina com a situação atual."


class CaixaJaAberto(ConflitoDeEstado):
    mensagem = "O caixa já está aberto. Faça o fechamento antes de abrir outro."


class CaixaFechado(ConflitoDeEstado):
    mensagem = "O caixa está fechado. Faça a abertura de caixa primeiro."


class MovimentoJaCancelado(ConflitoDeEstado):
    mensagem = "Este lançamento já foi cancelado."


class CancelamentoNaoPermitido(ConflitoDeEstado):
    mensagem = "Este lançamento não pode ser cancelado agora."


class SaldoInsuficiente(RegraDeNegocioViolada):
    """A operação deixaria o caixa com saldo negativo (422)."""

    mensagem = "O valor é maior do que o dinheiro que está no caixa."


class InstagramIndisponivel(Exception):
    """O Instagram não respondeu direito (fora do ar, token vencido, resposta estranha).

    Não é erro do usuário nem do nosso banco: o serviço captura esta exceção e
    segue com o que tem guardado, para o site nunca quebrar por causa do Instagram.
    """

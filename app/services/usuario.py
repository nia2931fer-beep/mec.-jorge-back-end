"""Operações de cadastro de usuários."""

from __future__ import annotations

from app.core.exceptions import EmailJaCadastrado, SenhaAtualIncorreta, ValorInvalido
from app.core.limitador import LimitadorDeTentativas
from app.core.papeis import PAPEL_CLIENTE
from app.core.security import HashDeSenha
from app.models import Usuario
from app.repositories import UsuarioRepositorio


# Erros seguidos da senha atual tolerados (janela do limitador: 15 minutos).
MAXIMO_FALHAS_DE_SENHA = 5


class UsuarioServico:
    """Operações de cadastro de usuários."""

    def __init__(
        self,
        repositorio: UsuarioRepositorio,
        hasher: HashDeSenha,
        limitador: LimitadorDeTentativas | None = None,
    ) -> None:
        self._repositorio = repositorio
        self._hasher = hasher
        # Opcional: o script criar_admin não precisa dele. Na API ele sempre vem (ver dependencies.py).
        self._limitador = limitador

    def cadastrar(
        self, nome: str, email: str, senha: str, papel: str = PAPEL_CLIENTE
    ) -> Usuario:
        """Cadastra um usuário com a senha protegida por hash.

        O `papel` só é informado por código de confiança (o script que cria o
        administrador). A rota pública NÃO o repassa: quem se cadastra pelo site
        é sempre cliente.

        Raises:
            EmailJaCadastrado: se o e-mail já estiver em uso (RN-01).
        """
        if self._repositorio.email_existe(email):
            raise EmailJaCadastrado()

        usuario = Usuario(nome=nome, email=email, papel=papel)
        usuario.definir_senha(senha, self._hasher)  # RN-05
        return self._repositorio.salvar(usuario)

    # ------------------------------ minha conta (Dia 11) ------------------------------
    def atualizar_perfil(
        self,
        usuario: Usuario,
        nome: str | None = None,
        email: str | None = None,
        senha_atual: str | None = None,
    ) -> Usuario:
        """Altera o nome e/ou o e-mail da PRÓPRIA conta (administrador ou cliente).

        Trocar o NOME é livre. Trocar o E-MAIL exige a senha atual: o e-mail é o que se
        usa para entrar, então quem pegasse um computador destravado não pode trocá-lo
        e tomar a conta. O papel (admin/cliente) nunca é alterado por aqui.

        Raises:
            SenhaAtualIncorreta: e-mail novo sem a senha atual certa.
            MuitasTentativas: errou a senha atual vezes demais há pouco.
            EmailJaCadastrado: o e-mail novo já é de outra conta.
            ValorInvalido: nome vazio.
        """
        if email is not None and Usuario.normalizar_email(email) != usuario.email:
            self._exigir_senha_atual(usuario, senha_atual)
            outro = self._repositorio.buscar_por_email(email)
            if outro is not None and outro.id != usuario.id:
                raise EmailJaCadastrado()
        usuario.atualizar_perfil(nome=nome, email=email)
        return self._repositorio.salvar(usuario)

    def trocar_senha(self, usuario: Usuario, senha_atual: str, senha_nova: str) -> None:
        """Troca a senha da PRÓPRIA conta, conferindo a senha atual.

        Raises:
            SenhaAtualIncorreta: a senha atual não confere.
            MuitasTentativas: errou a senha atual vezes demais há pouco.
            ValorInvalido: a nova senha é igual à atual.
        """
        self._exigir_senha_atual(usuario, senha_atual)
        if senha_nova == senha_atual:
            raise ValorInvalido("A nova senha precisa ser diferente da atual.")
        usuario.definir_senha(senha_nova, self._hasher)  # grava só o hash (RN-05)
        self._repositorio.salvar(usuario)

    def _exigir_senha_atual(self, usuario: Usuario, senha_atual: str | None) -> None:
        """Confere a senha atual, com limite de tentativas (protege contra adivinhação)."""
        chave = f"conta:{usuario.id}"
        if self._limitador is not None:
            self._limitador.verificar(chave, MAXIMO_FALHAS_DE_SENHA)
        if not senha_atual or not usuario.senha_confere(senha_atual, self._hasher):
            if self._limitador is not None:
                self._limitador.registrar_falha(chave)
            raise SenhaAtualIncorreta()
        if self._limitador is not None:
            self._limitador.limpar(chave)

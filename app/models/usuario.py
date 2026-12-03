"""Entidade Usuario: representa um usuário do sistema, com nome, e-mail, papel e senha (em hash)."""

from __future__ import annotations

from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.orm import validates

from app.core.datas import agora_utc
from app.core.exceptions import ValorInvalido
from app.core.papeis import PAPEIS_VALIDOS, PAPEL_ADMIN, PAPEL_CLIENTE
from app.core.security import HashDeSenha
from app.db.database import Base


class Usuario(Base):
    """Usuário do sistema."""

    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False)
    email = Column(String(180), nullable=False, unique=True, index=True)
    # Papel = nível de acesso ("client" ou "admin"). server_default faz o banco
    # preencher "client" também para linhas antigas, se a coluna for acrescentada depois.
    papel = Column(String(20), nullable=False, default=PAPEL_CLIENTE, server_default=PAPEL_CLIENTE)
    # O hash é privado: nenhuma camada acima precisa — nem deve — ler este
    # valor. Quem quiser conferir uma senha usa `senha_confere`.
    _senha_hash = Column("senha_hash", String(255), nullable=False)
    criado_em = Column(DateTime(timezone=True), nullable=False, default=agora_utc)

    def __init__(self, *, nome: str, email: str, papel: str = PAPEL_CLIENTE) -> None:
        """Cria um usuário ainda sem senha definida. """
        self.nome = nome
        self.email = self.normalizar_email(email)
        self.papel = papel

    @staticmethod
    def normalizar_email(email: str) -> str:
        """Normaliza o e-mail para facilitar comparações e buscas."""
        return email.strip().lower()

    @property
    def eh_admin(self) -> bool:
        """Informa se o usuário é administrador."""
        return self.papel == PAPEL_ADMIN

    def atualizar_perfil(self, nome: str | None = None, email: str | None = None) -> None:
        """Altera nome e/ou e-mail (só o que for informado). O papel NUNCA muda por aqui.

        O nome passa pelo @validates; o e-mail é normalizado (minúsculas, sem espaços),
        igual ao cadastro. Quem confere se o e-mail já é de outra pessoa é o serviço.
        """
        if nome is not None:
            self.nome = nome
        if email is not None:
            self.email = self.normalizar_email(email)

    def definir_senha(self, senha: str, hasher: HashDeSenha) -> None:
        """Define a senha do usuário, gravando apenas o hash. """
        self._senha_hash = hasher.gerar(senha)

    def senha_confere(self, senha: str, hasher: HashDeSenha) -> bool:
        """Informa se a senha apresentada corresponde à cadastrada."""
        return hasher.verificar(senha, self._senha_hash)

    @validates("nome")
    def _validar_nome(self, _campo: str, valor: str) -> str:
        if not valor or not valor.strip():
            raise ValorInvalido("O nome do usuário não pode ficar vazio.")
        return valor.strip()

    @validates("papel")
    def _validar_papel(self, _campo: str, valor: str) -> str:
        if valor not in PAPEIS_VALIDOS:
            raise ValorInvalido("Papel de usuário inválido.")
        return valor

    def __repr__(self) -> str:
        return f"<Usuario id={self.id} email={self.email!r} papel={self.papel!r}>"

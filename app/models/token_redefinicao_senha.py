"""Token de uso único para redefinição de senha."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from app.db.database import Base


class TokenRedefinicaoSenha(Base):
    """Armazena somente o hash do token enviado ao usuário."""

    __tablename__ = "tokens_redefinicao_senha"

    id = Column(Integer, primary_key=True)
    usuario_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    hash_token = Column(String(64), nullable=False, unique=True, index=True)
    expira_em = Column(DateTime(timezone=True), nullable=False, index=True)

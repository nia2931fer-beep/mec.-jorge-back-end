"""Peças compartilhadas pelos testes de API (hash falso e atalhos de cadastro/login)."""

from app.core.papeis import PAPEL_ADMIN
from app.core.security import HashDeSenha

SENHA = "segredo123"
EMAIL = "ana@exemplo.com"
EMAIL_ADMIN = "admin@exemplo.com"
SENHA_ADMIN = "admin1234"


class HashFake(HashDeSenha):
    """Hash instantâneo só para teste (o bcrypt de verdade é lento de propósito)."""

    def gerar(self, senha: str) -> str:
        return f"fake${senha}"

    def verificar(self, senha: str, hash_armazenado: str) -> bool:
        return hash_armazenado == f"fake${senha}"


def cadastrar(cliente, email=EMAIL, nome="Ana Souza"):
    resposta = cliente.post("/usuarios", json={"nome": nome, "email": email, "senha": SENHA})
    assert resposta.status_code == 201
    return resposta.json()


def entrar(cliente, email=EMAIL, senha=SENHA):
    return cliente.post("/auth/login", json={"email": email, "senha": senha})


def criar_admin(email=EMAIL_ADMIN, senha=SENHA_ADMIN):
    """Cria um admin direto pelo serviço (o jeito real é o script criar_admin)."""
    from app.db.database import SessionLocal
    from app.repositories import UsuarioRepositorio
    from app.services import UsuarioServico

    with SessionLocal() as sessao:
        UsuarioServico(UsuarioRepositorio(sessao), HashFake()).cadastrar(
            "Admin", email, senha, papel=PAPEL_ADMIN
        )


def entrar_como_admin(cliente):
    criar_admin()
    assert entrar(cliente, EMAIL_ADMIN, SENHA_ADMIN).status_code == 200

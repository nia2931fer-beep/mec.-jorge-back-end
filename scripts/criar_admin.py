"""Cria o usuário administrador (Jorge, Liliam...).

Uso, na raiz do projeto, com o venv ativo:

    python -m scripts.criar_admin

Por que um script e não uma rota? Porque a rota de cadastro é pública e só cria
CLIENTES. Se houvesse um jeito de pedir "quero ser admin" pela internet, qualquer
pessoa o usaria. Administrador só nasce aqui, por quem tem acesso ao servidor.

A senha é pedida no terminal (não aparece enquanto digita) e nunca fica em arquivo.
"""

from __future__ import annotations

import sys
from getpass import getpass

from pydantic import ValidationError

from app.core.exceptions import ErroDeDominio
from app.core.papeis import PAPEL_ADMIN
from app.core.security import HashBcrypt
from app.db.database import SessionLocal, criar_tabelas
from app.repositories import UsuarioRepositorio
from app.schemas import UsuarioCreate
from app.services import UsuarioServico


def main() -> int:
    """Pergunta os dados, valida com as MESMAS regras do cadastro e grava o admin."""
    criar_tabelas()  # garante que a tabela existe (e que o banco está acessível)

    nome = input("Nome do administrador: ")
    email = input("E-mail: ")
    senha = getpass("Senha (não aparece enquanto digita): ")
    if senha != getpass("Repita a senha: "):
        print("As senhas não são iguais. Nada foi criado.")
        return 1

    # Reaproveita o schema do cadastro: mesmas regras de nome, e-mail e senha.
    try:
        dados = UsuarioCreate(nome=nome, email=email, senha=senha)
    except ValidationError as erro:
        for problema in erro.errors():
            print(f"- {problema['loc'][-1]}: {problema['msg']}")
        print("Nada foi criado.")
        return 1

    with SessionLocal() as sessao:
        servico = UsuarioServico(UsuarioRepositorio(sessao), HashBcrypt())
        try:
            usuario = servico.cadastrar(dados.nome, dados.email, dados.senha, papel=PAPEL_ADMIN)
        except ErroDeDominio as erro:
            print(f"{erro.mensagem} Nada foi criado.")
            return 1

    print(f"Administrador criado: {usuario.nome} <{usuario.email}>")
    return 0


if __name__ == "__main__":
    sys.exit(main())

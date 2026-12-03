"""Contrato de entrada de "Minha conta" (Pydantic)."""

import pytest

pytest.importorskip("pydantic")
pytest.importorskip("email_validator")

from pydantic import ValidationError  # noqa: E402

from app.schemas.usuario import PerfilUpdate, SenhaUpdate  # noqa: E402


def test_perfil_so_traz_o_que_foi_enviado_e_tira_espacos():
    dados = PerfilUpdate.model_validate({"nome": "  Ana  "})
    assert dados.model_dump(exclude_unset=True) == {"nome": "Ana"}


def test_perfil_aceita_camel_case_na_senha_atual():
    dados = PerfilUpdate.model_validate({"email": "a@b.com", "senhaAtual": "x"})
    assert dados.senha_atual == "x"


def test_perfil_nao_tem_campo_papel():
    assert "papel" not in PerfilUpdate.model_fields


def test_perfil_recusa_nome_so_de_espacos_e_email_ruim():
    with pytest.raises(ValidationError):
        PerfilUpdate.model_validate({"nome": "   "})
    with pytest.raises(ValidationError):
        PerfilUpdate.model_validate({"email": "ruim"})


def test_senha_nova_minimo_6_e_maximo_72_bytes():
    SenhaUpdate.model_validate({"senhaAtual": "x", "senhaNova": "123456"})
    with pytest.raises(ValidationError):
        SenhaUpdate.model_validate({"senhaAtual": "x", "senhaNova": "12345"})
    with pytest.raises(ValidationError):
        SenhaUpdate.model_validate({"senhaAtual": "x", "senhaNova": "a" * 73})
    with pytest.raises(ValidationError):
        SenhaUpdate.model_validate({"senhaAtual": "x", "senhaNova": "é" * 37})  # 74 bytes

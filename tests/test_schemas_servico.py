"""Contrato de entrada dos serviços (Pydantic)."""

import pytest

pytest.importorskip("pydantic")
pytest.importorskip("email_validator")  # app.schemas importa o schema de usuário (EmailStr)

from pydantic import ValidationError  # noqa: E402

from app.schemas.servico_da_oficina import ServicoCreate, ServicoUpdate  # noqa: E402


def test_create_tira_espacos_e_usa_padroes():
    dados = ServicoCreate(title="  Pneus ")
    assert dados.title == "Pneus" and dados.icon == "wrench" and dados.details == ""


def test_create_recusa_titulo_so_de_espacos():
    with pytest.raises(ValidationError):
        ServicoCreate(title="   ")


def test_update_so_traz_o_que_foi_enviado():
    assert ServicoUpdate(title="Novo").model_dump(exclude_unset=True) == {"title": "Novo"}

"""Contrato de entrada das novidades (Pydantic)."""

import pytest

pytest.importorskip("pydantic")
pytest.importorskip("email_validator")  # app.schemas importa o schema de usuário (EmailStr)

from pydantic import ValidationError  # noqa: E402

from app.schemas.novidade import NovidadeCreate, NovidadeUpdate  # noqa: E402


def test_create_tira_espacos_e_usa_padroes():
    dados = NovidadeCreate(title="  Oi ")
    assert dados.title == "Oi" and dados.kind == "novidade" and dados.published_at is None


def test_create_recusa_titulo_so_de_espacos():
    with pytest.raises(ValidationError):
        NovidadeCreate(title="   ")


def test_data_aceita_camel_case_e_ganha_fuso_utc():
    dados = NovidadeCreate.model_validate({"title": "A", "publishedAt": "2030-01-01T12:00:00"})
    assert dados.published_at.tzinfo is not None


def test_update_so_traz_o_que_foi_enviado():
    assert NovidadeUpdate(title="Novo").model_dump(exclude_unset=True) == {"title": "Novo"}

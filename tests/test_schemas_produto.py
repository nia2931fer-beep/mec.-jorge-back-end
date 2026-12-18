"""Testes dos schemas de produto (só Pydantic: não precisam de FastAPI nem de banco)."""

import pytest

pytest.importorskip("pydantic")
pytest.importorskip("email_validator")  # app.schemas importa o schema de usuário, que usa e-mail
from pydantic import ValidationError  # noqa: E402

from app.schemas.produto import ProdutoAdminOut, ProdutoCreate, ProdutoOut, ProdutoUpdate  # noqa: E402


def test_cadastro_minimo_usa_marca_e_descricao_padrao():
    dados = ProdutoCreate(name="Vela de ignição", category="Elétrica")
    assert dados.brand == "A definir" and dados.description == ""


def test_espacos_nas_pontas_sao_removidos():
    dados = ProdutoCreate(name="  Vela  ", category="Filtros ", brand=" NGK ", description=" Jogo com 4. ")
    assert (dados.name, dados.category, dados.brand, dados.description) == ("Vela", "Filtros", "NGK", "Jogo com 4.")


def test_nome_vazio_ou_so_espacos_e_recusado():
    for nome in ("", "     "):
        with pytest.raises(ValidationError):
            ProdutoCreate(name=nome, category="X")


def test_campos_obrigatorios_e_limites():
    with pytest.raises(ValidationError):
        ProdutoCreate(name="X")  # sem categoria
    with pytest.raises(ValidationError):
        ProdutoCreate(name="x" * 121, category="X")
    with pytest.raises(ValidationError):
        ProdutoCreate(name="X", category="Y", description="d" * 501)


def test_cadastro_nao_tem_campo_de_preco():
    assert not any("pre" in campo for campo in ProdutoCreate.model_fields)
    assert not any("pre" in campo for campo in ProdutoAdminOut.model_fields)


def test_edicao_so_leva_o_que_foi_enviado():
    assert ProdutoUpdate(active=True).model_dump(exclude_unset=True) == {"active": True}
    assert ProdutoUpdate(name=" Novo ").model_dump(exclude_unset=True) == {"name": "Novo"}
    assert ProdutoUpdate().model_dump(exclude_unset=True) == {}


def test_saida_publica_tem_exatamente_os_campos_que_o_front_le():
    assert set(ProdutoOut.model_fields) == {"id", "name", "brand", "category", "section", "description", "image"}
    assert set(ProdutoAdminOut.model_fields) == set(ProdutoOut.model_fields) | {"active"}

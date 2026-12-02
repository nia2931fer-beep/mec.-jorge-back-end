"""Regras da entidade Novidade (não precisam de banco nem de HTTP)."""

from datetime import datetime, timedelta, timezone

import pytest

pytest.importorskip("sqlalchemy")

from app.core.exceptions import ValorInvalido  # noqa: E402
from app.models.novidade import TIPOS_PERMITIDOS, Novidade  # noqa: E402


def test_titulo_e_limpo_e_obrigatorio():
    assert Novidade(title="  Oi ").title == "Oi"
    with pytest.raises(ValorInvalido):
        Novidade(title="   ")


def test_tipo_vazio_vira_padrao_e_invalido_e_recusado():
    assert Novidade(title="A", kind="").kind == "novidade"
    with pytest.raises(ValorInvalido):
        Novidade(title="A", kind="fofoca")


def test_todos_os_tipos_da_lista_sao_aceitos():
    for tipo in TIPOS_PERMITIDOS:
        assert Novidade(title="A", kind=tipo).kind == tipo


def test_sem_data_publica_agora_e_data_sem_fuso_vira_utc():
    assert Novidade(title="A").published_at.tzinfo is not None
    ingenua = datetime(2030, 1, 1, 12, 0)
    assert Novidade(title="A", published_at=ingenua).published_at.tzinfo == timezone.utc


def test_data_com_outro_fuso_e_convertida_para_utc():
    fuso = timezone(timedelta(hours=-3))
    n = Novidade(title="A", published_at=datetime(2030, 1, 1, 9, 0, tzinfo=fuso))
    assert n.published_at == datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)


def test_esta_publicada_depende_da_data_e_de_estar_ativa():
    agora = datetime.now(timezone.utc)
    passada = Novidade(title="A", published_at=agora - timedelta(hours=1))
    futura = Novidade(title="B", published_at=agora + timedelta(hours=1))
    assert passada.esta_publicada(agora) and not futura.esta_publicada(agora)
    passada.esconder()
    assert not passada.esta_publicada(agora)


def test_active_so_aceita_booleano_e_atualizar_recusa_campo_estranho():
    n = Novidade(title="A")
    with pytest.raises(ValorInvalido):
        n.active = None
    with pytest.raises(ValorInvalido):
        n.atualizar(id=5)


def test_limites_de_tamanho():
    with pytest.raises(ValorInvalido):
        Novidade(title="A", summary="x" * 301)
    with pytest.raises(ValorInvalido):
        Novidade(title="A", body="x" * 5001)

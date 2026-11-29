"""Testes da regra pura de lembretes (sem banco, sem e-mail, sem internet)."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.core.lembretes import escolher_devidos
from app.core.servicos import Servico, dados_do_servico

HOJE = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def pedido(id, dias_atras, servico="troca_de_oleo", email="ana@exemplo.com",
           aceita=True, enviado=None):
    """Uma mensagem de mentira com só os campos que a regra olha."""
    return SimpleNamespace(
        id=id,
        email=email,
        servico=servico,
        aceita_lembretes=aceita,
        lembrete_enviado_em=enviado,
        criado_em=HOJE - timedelta(days=dias_atras),
    )


def ids(lista):
    return [m.id for m in lista]


def test_catalogo_tem_todos_os_servicos_e_prazos():
    assert dados_do_servico("troca_de_oleo").meses_para_lembrar == 6
    assert dados_do_servico("revisao").meses_para_lembrar == 12
    assert dados_do_servico("outro").meses_para_lembrar is None
    assert dados_do_servico("inexistente") is None
    assert {s.value for s in Servico} == {"troca_de_oleo", "revisao", "freios", "alinhamento", "outro"}


def test_oleo_vence_com_180_dias_e_nao_antes():
    assert ids(escolher_devidos([pedido(1, 180)], HOJE)) == [1]
    assert ids(escolher_devidos([pedido(1, 179)], HOJE)) == []


def test_revisao_so_vence_com_360_dias():
    assert ids(escolher_devidos([pedido(1, 200, servico="revisao")], HOJE)) == []
    assert ids(escolher_devidos([pedido(1, 360, servico="revisao")], HOJE)) == [1]


def test_so_o_pedido_mais_recente_do_mesmo_servico_conta():
    """Pediu óleo há 400 dias e de novo há 30: o antigo deixa de valer."""
    assert ids(escolher_devidos([pedido(1, 400), pedido(2, 30)], HOJE)) == []


def test_pedidos_de_servicos_diferentes_sao_independentes():
    devidos = escolher_devidos([pedido(1, 200, "troca_de_oleo"), pedido(2, 10, "revisao")], HOJE)
    assert ids(devidos) == [1]


def test_clientes_diferentes_sao_independentes():
    devidos = escolher_devidos([pedido(1, 200, email="a@x.com"), pedido(2, 10, email="b@x.com")], HOJE)
    assert ids(devidos) == [1]


def test_quem_nao_aceitou_nao_recebe():
    assert escolher_devidos([pedido(1, 300, aceita=False)], HOJE) == []


def test_cancelamento_no_pedido_mais_novo_vale_para_o_antigo():
    """O pedido mais recente (sem aceite) é quem manda: o antigo não gera e-mail."""
    assert escolher_devidos([pedido(1, 300, aceita=True), pedido(2, 250, aceita=False)], HOJE) == []


def test_lembrete_ja_enviado_nao_repete():
    assert escolher_devidos([pedido(1, 300, enviado=HOJE)], HOJE) == []


def test_servico_outro_e_servico_desconhecido_nao_geram_lembrete():
    assert escolher_devidos([pedido(1, 900, "outro"), pedido(2, 900, "xyz")], HOJE) == []


def test_sem_email_ou_sem_servico_e_ignorado():
    assert escolher_devidos([pedido(1, 300, email=None), pedido(2, 300, servico=None)], HOJE) == []


def test_data_sem_fuso_do_sqlite_e_tratada_como_utc():
    antigo = pedido(1, 200)
    antigo.criado_em = antigo.criado_em.replace(tzinfo=None)  # como o SQLite devolve
    assert ids(escolher_devidos([antigo], HOJE)) == [1]


def test_resultado_vem_do_mais_antigo_para_o_mais_novo():
    devidos = escolher_devidos(
        [pedido(1, 200, email="a@x.com"), pedido(2, 400, email="b@x.com")], HOJE
    )
    assert ids(devidos) == [2, 1]

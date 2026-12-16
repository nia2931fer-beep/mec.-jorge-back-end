"""Testes da API do caixa (banco em memória). Rodam no seu computador, com o ambiente instalado."""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("bcrypt")
pytest.importorskip("httpx")
pytest.importorskip("multipart")
pytest.importorskip("openpyxl")

from io import BytesIO  # noqa: E402

from tests.ajudantes import cadastrar, entrar, entrar_como_admin  # noqa: E402


@pytest.fixture
def admin(cliente):
    entrar_como_admin(cliente)
    return cliente


def lancar(cliente, tipo, valor, descricao=""):
    return cliente.post("/caixa/movimentos", json={"tipo": tipo, "valor": valor, "descricao": descricao})


def dia_de_caixa(cliente):
    """Roda o exemplo do cliente: abertura 60, saídas 10 e 20, entradas 100 e 50."""
    for tipo, valor in (("abertura", 60), ("saida", 10), ("saida", 20), ("entrada", 100), ("entrada", 50)):
        assert lancar(cliente, tipo, valor).status_code == 201


# ------------------------------ permissões ------------------------------
ROTAS = [
    ("get", "/caixa/situacao"),
    ("get", "/caixa/mes"),
    ("get", "/caixa/excel"),
    ("post", "/caixa/movimentos"),
    ("post", "/caixa/movimentos/1/cancelar"),
]


@pytest.mark.parametrize("metodo, rota", ROTAS)
def test_sem_login_e_401(cliente, metodo, rota):
    assert getattr(cliente, metodo)(rota).status_code == 401


@pytest.mark.parametrize("metodo, rota", ROTAS)
def test_cliente_comum_e_403(cliente, metodo, rota):
    cadastrar(cliente)
    assert entrar(cliente).status_code == 200
    assert getattr(cliente, metodo)(rota).status_code == 403


# ------------------------------ situação e lançamentos ------------------------------
def test_caixa_novo_esta_fechado_e_so_permite_abrir(admin):
    corpo = admin.get("/caixa/situacao").json()
    assert corpo["aberto"] is False and corpo["saldo"] == 0 and corpo["tiposPermitidos"] == ["abertura"]


def test_exemplo_do_cliente_fecha_com_sobra_de_20(admin):
    dia_de_caixa(admin)
    situacao = admin.get("/caixa/situacao").json()
    assert situacao["aberto"] is True and situacao["saldo"] == 180
    assert situacao["tiposPermitidos"] == ["entrada", "saida", "fechamento"]

    resposta = lancar(admin, "fechamento", 200)
    corpo = resposta.json()
    assert resposta.status_code == 201
    assert (corpo["esperado"], corpo["diferenca"], corpo["saldoApos"]) == (180, 20, 200)
    assert corpo["tipoRotulo"] == "Fechamento de caixa" and corpo["usuarioNome"] == "Admin"
    assert admin.get("/caixa/situacao").json()["aberto"] is False


def test_valor_com_centavos_e_exato(admin):
    lancar(admin, "abertura", 0.1)
    corpo = lancar(admin, "entrada", 0.2).json()
    assert corpo["saldoApos"] == 0.3  # com float puro daria 0.30000000000000004


def test_entrada_sem_abertura_e_409(admin):
    resposta = lancar(admin, "entrada", 10)
    assert resposta.status_code == 409 and "abertura" in resposta.json()["detail"]


def test_abrir_duas_vezes_e_409(admin):
    lancar(admin, "abertura", 60)
    assert lancar(admin, "abertura", 10).status_code == 409


def test_saida_maior_que_o_saldo_e_422_com_o_saldo_na_mensagem(admin):
    lancar(admin, "abertura", 60)
    resposta = lancar(admin, "saida", 60.01)
    assert resposta.status_code == 422 and "R$ 60,00" in resposta.json()["detail"]


@pytest.mark.parametrize("corpo, trecho", [
    ({"tipo": "entrada", "valor": -5}, "valor"),
    ({"tipo": "entrada", "valor": 10.123}, "2 casas"),
    ({"tipo": "entrada", "valor": "abc"}, "número"),
    ({"tipo": "doacao", "valor": 10}, "tipo"),
    ({"valor": 10}, "tipo"),
    ({"tipo": "entrada"}, "valor"),
])
def test_dados_invalidos_sao_422_em_portugues(admin, corpo, trecho):
    lancar(admin, "abertura", 60)
    resposta = admin.post("/caixa/movimentos", json=corpo)
    assert resposta.status_code == 422 and trecho in resposta.json()["detail"]


def test_entrada_de_zero_e_422(admin):
    lancar(admin, "abertura", 60)
    assert lancar(admin, "entrada", 0).status_code == 422


# ------------------------------ cancelamento ------------------------------
def test_cancelar_entrada_com_caixa_aberto(admin):
    dia_de_caixa(admin)
    resposta = admin.post("/caixa/movimentos/5/cancelar", json={"motivo": "Lancei duas vezes"})
    corpo = resposta.json()
    assert resposta.status_code == 200 and corpo["cancelado"] is True
    assert corpo["motivoCancelamento"] == "Lancei duas vezes" and corpo["canceladoPor"] == "Admin"
    assert admin.get("/caixa/situacao").json()["saldo"] == 130


def test_cancelar_lancamento_de_caixa_fechado_pede_cancelar_o_fechamento_antes(admin):
    dia_de_caixa(admin)
    fechamento = lancar(admin, "fechamento", 200).json()
    assert admin.post("/caixa/movimentos/5/cancelar", json={"motivo": "Errei"}).status_code == 409
    assert admin.post(f"/caixa/movimentos/{fechamento['id']}/cancelar", json={"motivo": "Contei errado"}).status_code == 200
    assert admin.get("/caixa/situacao").json()["aberto"] is True  # o caixa reabriu
    assert admin.post("/caixa/movimentos/5/cancelar", json={"motivo": "Errei"}).status_code == 200


def test_cancelar_duas_vezes_e_409_e_id_inexistente_e_404(admin):
    dia_de_caixa(admin)
    admin.post("/caixa/movimentos/5/cancelar", json={"motivo": "Errei"})
    assert admin.post("/caixa/movimentos/5/cancelar", json={"motivo": "Errei"}).status_code == 409
    assert admin.post("/caixa/movimentos/999/cancelar", json={"motivo": "Errei"}).status_code == 404


def test_cancelar_sem_motivo_e_422(admin):
    dia_de_caixa(admin)
    assert admin.post("/caixa/movimentos/5/cancelar", json={}).status_code == 422
    assert admin.post("/caixa/movimentos/5/cancelar", json={"motivo": "ab"}).status_code == 422


# ------------------------------ o mês ------------------------------
def test_mes_agrupa_em_semanas_com_totais(admin):
    dia_de_caixa(admin)
    lancar(admin, "fechamento", 200)
    corpo = admin.get("/caixa/mes").json()
    assert len(corpo["mes"]) == 7 and corpo["titulo"].endswith(corpo["mes"][:4])
    semanas_com_lancamento = [s for s in corpo["semanas"] if s["movimentos"]]
    assert len(semanas_com_lancamento) == 1
    totais = semanas_com_lancamento[0]["totais"]
    assert (totais["aberturas"], totais["entradas"], totais["saidas"]) == (60, 150, 30)
    assert (totais["fechamentos"], totais["esperado"], totais["diferenca"], totais["qtdFechamentos"]) == (200, 180, 20, 1)


def test_mes_de_outro_periodo_vem_vazio_e_mes_invalido_e_422(admin):
    dia_de_caixa(admin)
    vazio = admin.get("/caixa/mes", params={"mes": "2020-01"}).json()
    assert all(s["movimentos"] == [] for s in vazio["semanas"])
    assert admin.get("/caixa/mes", params={"mes": "janeiro"}).status_code == 422


# ------------------------------ excel ------------------------------
def test_excel_baixa_um_xlsx_com_as_abas_do_mes(admin):
    openpyxl = pytest.importorskip("openpyxl")
    dia_de_caixa(admin)
    resposta = admin.get("/caixa/excel")
    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("application/vnd.openxmlformats")
    assert resposta.headers["content-disposition"].startswith("attachment; filename=\"caixa-")
    assert resposta.headers["cache-control"] == "no-store"
    arquivo = openpyxl.load_workbook(BytesIO(resposta.content))
    assert arquivo.sheetnames[0] == "Resumo" and "Semana 1" in arquivo.sheetnames


def test_excel_com_mes_invalido_e_422(admin):
    assert admin.get("/caixa/excel", params={"mes": "2026-99"}).status_code == 422

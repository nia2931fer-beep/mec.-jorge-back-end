"""Testes dos lembretes por e-mail, de ponta a ponta (formulário -> banco -> e-mail -> cancelar).

O "tempo" é simulado com um relógio falso e o e-mail, com um enviador falso:
nada espera de verdade e nada sai da máquina.
"""

import re
from datetime import timedelta

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("bcrypt")
pytest.importorskip("httpx")

from app.core.cancelamento import TokenDeCancelamento  # noqa: E402
from app.core.datas import agora_utc  # noqa: E402
from app.core.envio_email import EnviadorDeEmail  # noqa: E402
from app.core.exceptions import EmailNaoEnviado  # noqa: E402
from tests.ajudantes import entrar_como_admin  # noqa: E402
from tests.conftest import CHAVE_DE_TESTE  # noqa: E402

VALIDA = {
    "nome": "Carlos Lima",
    "telefone": "(35) 99804-8483",
    "texto": "Quero trocar o óleo do meu carro.",
    "email": "Carlos@Exemplo.com",
    "servico": "troca_de_oleo",
    "aceitaLembretes": True,
}


class EnviadorFalso(EnviadorDeEmail):
    """Anota os e-mails em vez de enviar. Com `falhar=True`, simula o provedor fora do ar."""

    def __init__(self, falhar: bool = False) -> None:
        self.enviados: list[tuple[str, str, str]] = []
        self.falhar = falhar

    def enviar(self, para: str, assunto: str, texto: str) -> None:
        if self.falhar:
            raise EmailNaoEnviado()
        self.enviados.append((para, assunto, texto))


def enviar(cliente, **mudancas):
    return cliente.post("/mensagens", json={**VALIDA, **mudancas})


def rodar_lembretes(enviador, dias_no_futuro):
    """Roda o envio de lembretes como se hoje fosse daqui a `dias_no_futuro` dias."""
    from app.db.database import SessionLocal
    from app.repositories import MensagemRepositorio
    from app.services import LembreteServico

    with SessionLocal() as sessao:
        servico = LembreteServico(
            MensagemRepositorio(sessao),
            enviador,
            TokenDeCancelamento(CHAVE_DE_TESTE),
            "http://localhost:5173",
            relogio=lambda: agora_utc() + timedelta(days=dias_no_futuro),
        )
        return servico.enviar_vencidos()


# ------------------------------ formulário ----------------------------
def test_envio_guarda_email_servico_e_aceite(cliente):
    assert enviar(cliente).status_code == 201
    entrar_como_admin(cliente)
    item = cliente.get("/mensagens").json()["itens"][0]
    assert item["email"] == "carlos@exemplo.com"  # normalizado para minúsculas
    assert item["servico"] == "troca_de_oleo"
    assert item["aceitaLembretes"] is True


def test_aceitar_lembretes_exige_email(cliente):
    resposta = enviar(cliente, email=None)
    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "Para receber lembretes, informe seu e-mail."


def test_aceitar_lembretes_exige_servico(cliente):
    resposta = enviar(cliente, servico=None)
    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "Para receber lembretes, escolha o serviço."


def test_email_invalido_da_422(cliente):
    resposta = enviar(cliente, email="isso-nao-e-email")
    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "Informe um e-mail válido."


def test_servico_fora_da_lista_da_422(cliente):
    resposta = enviar(cliente, servico="lavagem_de_ouro")
    assert resposta.status_code == 422
    assert "servico" in resposta.json()["detail"]


def test_sem_aceite_o_email_pode_ficar_em_branco(cliente):
    """Quem não quer lembretes não precisa informar e-mail nem serviço."""
    assert enviar(cliente, email=None, servico=None, aceitaLembretes=False).status_code == 201


# --------------------------- envio dos lembretes ----------------------
def test_ainda_nao_venceu_nao_envia(cliente):
    enviar(cliente)
    enviador = EnviadorFalso()
    assert rodar_lembretes(enviador, dias_no_futuro=100).enviados == 0
    assert enviador.enviados == []


def test_venceu_envia_um_email_com_link_de_cancelar_e_nao_repete(cliente):
    enviar(cliente)
    enviador = EnviadorFalso()

    resultado = rodar_lembretes(enviador, dias_no_futuro=181)
    assert (resultado.enviados, resultado.falhas) == (1, 0)
    para, assunto, corpo = enviador.enviados[0]
    assert para == "carlos@exemplo.com"
    assert "troca de óleo" in assunto
    assert "Olá, Carlos!" in corpo
    assert "http://localhost:5173/cancelar-lembretes?token=" in corpo

    # Segunda execução no mesmo dia: já foi enviado, não repete.
    assert rodar_lembretes(enviador, dias_no_futuro=181).enviados == 0
    assert len(enviador.enviados) == 1


def test_falha_do_provedor_nao_marca_como_enviado_e_tenta_de_novo(cliente):
    enviar(cliente)
    resultado = rodar_lembretes(EnviadorFalso(falhar=True), dias_no_futuro=181)
    assert (resultado.enviados, resultado.falhas) == (0, 1)
    # No dia seguinte o provedor voltou: o lembrete sai.
    assert rodar_lembretes(EnviadorFalso(), dias_no_futuro=182).enviados == 1


def test_novo_pedido_adia_o_lembrete_do_antigo(cliente):
    enviar(cliente)
    enviar(cliente)  # pedido mais recente do mesmo serviço
    enviador = EnviadorFalso()
    # Os dois têm a mesma idade, mas só o mais recente conta: 1 e-mail, não 2.
    assert rodar_lembretes(enviador, dias_no_futuro=181).enviados == 1


# ------------------------------ cancelamento --------------------------
def _token_do_email(enviador):
    return re.search(r"token=(\S+)", enviador.enviados[0][2]).group(1)


def test_cancelar_pelo_link_desliga_os_lembretes(cliente):
    enviar(cliente)
    enviador = EnviadorFalso()
    rodar_lembretes(enviador, dias_no_futuro=181)

    resposta = cliente.post("/lembretes/cancelar", json={"token": _token_do_email(enviador)})
    assert resposta.status_code == 200
    assert "não receberá mais" in resposta.json()["mensagem"]

    entrar_como_admin(cliente)
    assert cliente.get("/mensagens").json()["itens"][0]["aceitaLembretes"] is False


def test_cancelar_duas_vezes_nao_da_erro(cliente):
    enviar(cliente)
    enviador = EnviadorFalso()
    rodar_lembretes(enviador, dias_no_futuro=181)
    token = _token_do_email(enviador)
    assert cliente.post("/lembretes/cancelar", json={"token": token}).status_code == 200
    assert cliente.post("/lembretes/cancelar", json={"token": token}).status_code == 200


def test_token_falso_da_400(cliente):
    resposta = cliente.post("/lembretes/cancelar", json={"token": "isto-nao-e-um-token-valido"})
    assert resposta.status_code == 400
    assert resposta.json()["detail"] == "Este link de cancelamento é inválido ou expirou."


def test_token_de_outra_chave_da_400(cliente):
    falso = TokenDeCancelamento("z" * 48).emitir("carlos@exemplo.com")
    assert cliente.post("/lembretes/cancelar", json={"token": falso}).status_code == 400


def test_token_curto_demais_da_422(cliente):
    assert cliente.post("/lembretes/cancelar", json={"token": "x"}).status_code == 422

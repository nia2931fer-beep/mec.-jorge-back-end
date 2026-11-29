"""Testes do token do link de cancelar lembretes."""

import jwt

from app.core.cancelamento import TokenDeCancelamento
from app.core.tokens import TokenJWT

CHAVE = "c" * 48


def test_token_emitido_volta_com_o_mesmo_email():
    token = TokenDeCancelamento(CHAVE).emitir("ana@exemplo.com")
    assert TokenDeCancelamento(CHAVE).validar(token) == "ana@exemplo.com"


def test_lixo_e_token_adulterado_sao_recusados():
    emissor = TokenDeCancelamento(CHAVE)
    assert emissor.validar("lixo") is None
    assert emissor.validar(emissor.emitir("ana@exemplo.com") + "x") is None


def test_token_assinado_com_outra_chave_e_recusado():
    falso = TokenDeCancelamento("z" * 48).emitir("ana@exemplo.com")
    assert TokenDeCancelamento(CHAVE).validar(falso) is None


def test_token_vencido_e_recusado():
    vencido = TokenDeCancelamento(CHAVE, dias=-1).emitir("ana@exemplo.com")
    assert TokenDeCancelamento(CHAVE).validar(vencido) is None


def test_token_de_login_nao_serve_para_cancelar():
    login = TokenJWT(CHAVE, horas=8).emitir(1)
    assert TokenDeCancelamento(CHAVE).validar(login) is None


def test_token_de_cancelamento_nao_serve_como_login():
    cancelar = TokenDeCancelamento(CHAVE).emitir("ana@exemplo.com")
    assert TokenJWT(CHAVE, horas=8).validar(cancelar) is None


def test_token_sem_assinatura_alg_none_e_recusado():
    sem_assinatura = jwt.encode({"sub": "a@x.com", "fin": "cancelar_lembretes"}, key=None, algorithm="none")
    assert TokenDeCancelamento(CHAVE).validar(sem_assinatura) is None

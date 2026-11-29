"""Testes do token de sessão (JWT): só precisam da biblioteca PyJWT."""

import jwt

from app.core.datas import agora_utc
from app.core.tokens import ALGORITMO, TokenJWT

CHAVE = "uma-chave-de-teste-com-mais-de-32-caracteres"


def test_token_valido_devolve_o_id_do_usuario():
    emissor = TokenJWT(CHAVE, horas=8)
    assert emissor.validar(emissor.emitir(42)) == 42


def test_token_vencido_nao_vale():
    emissor = TokenJWT(CHAVE, horas=-1)  # já nasce vencido
    assert emissor.validar(emissor.emitir(42)) is None


def test_token_assinado_com_outra_chave_nao_vale():
    de_outro = TokenJWT("outra-chave-bem-longa-0123456789-abcdefgh", horas=8)
    assert TokenJWT(CHAVE, horas=8).validar(de_outro.emitir(42)) is None


def test_lixo_nao_vale():
    emissor = TokenJWT(CHAVE, horas=8)
    for lixo in ["", "abc", "a.b.c", "Bearer xyz", "x" * 500]:
        assert emissor.validar(lixo) is None


def test_token_adulterado_nao_vale():
    emissor = TokenJWT(CHAVE, horas=8)
    cabecalho, carga, assinatura = emissor.emitir(1).split(".")
    adulterado = ".".join([cabecalho, carga, assinatura[:-2] + "AA"])
    assert emissor.validar(adulterado) is None


def test_token_sem_assinatura_alg_none_nao_vale():
    """Ataque clássico: token que declara 'alg: none' (sem assinatura) precisa ser recusado."""
    agora = agora_utc()
    sem_assinatura = jwt.encode(
        {"sub": "1", "iat": agora, "exp": agora.replace(year=agora.year + 1)},
        key=None,
        algorithm="none",
    )
    assert TokenJWT(CHAVE, horas=8).validar(sem_assinatura) is None


def test_token_sem_campos_obrigatorios_nao_vale():
    sem_sub = jwt.encode({"exp": agora_utc().replace(year=agora_utc().year + 1)}, CHAVE, algorithm=ALGORITMO)
    assert TokenJWT(CHAVE, horas=8).validar(sem_sub) is None


def test_sub_que_nao_e_numero_nao_vale():
    agora = agora_utc()
    falso = jwt.encode(
        {"sub": "abc", "iat": agora, "exp": agora.replace(year=agora.year + 1)},
        CHAVE,
        algorithm=ALGORITMO,
    )
    assert TokenJWT(CHAVE, horas=8).validar(falso) is None

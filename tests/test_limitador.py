"""Testes do limitador de tentativas, com um relógio falso (sem esperar de verdade)."""

import pytest

from app.core.exceptions import MuitasTentativas
from app.core.limitador import LimitadorDeTentativas


class RelogioFalso:
    """Relógio que só anda quando o teste manda."""

    def __init__(self) -> None:
        self.agora = 1000.0

    def __call__(self) -> float:
        return self.agora

    def avancar(self, segundos: float) -> None:
        self.agora += segundos


def _novo():
    relogio = RelogioFalso()
    return LimitadorDeTentativas(janela_segundos=900, relogio=relogio), relogio


def test_permite_ate_o_maximo_e_bloqueia_depois():
    limitador, _ = _novo()
    for _ in range(4):
        limitador.verificar("email:a", maximo=5)
        limitador.registrar_falha("email:a")
    limitador.verificar("email:a", maximo=5)  # 4 falhas: ainda pode tentar
    limitador.registrar_falha("email:a")  # 5ª falha
    with pytest.raises(MuitasTentativas):
        limitador.verificar("email:a", maximo=5)


def test_chaves_diferentes_nao_se_misturam():
    limitador, _ = _novo()
    for _ in range(5):
        limitador.registrar_falha("email:a")
    limitador.verificar("email:b", maximo=5)  # outra conta não é afetada


def test_bloqueio_acaba_depois_da_janela():
    limitador, relogio = _novo()
    for _ in range(5):
        limitador.registrar_falha("email:a")
    with pytest.raises(MuitasTentativas):
        limitador.verificar("email:a", maximo=5)
    relogio.avancar(901)  # passou a janela de 15 minutos
    limitador.verificar("email:a", maximo=5)


def test_limpar_zera_a_contagem():
    limitador, _ = _novo()
    for _ in range(5):
        limitador.registrar_falha("email:a")
    limitador.limpar("email:a")
    limitador.verificar("email:a", maximo=5)


def test_falhas_antigas_saem_da_conta_aos_poucos():
    limitador, relogio = _novo()
    for _ in range(3):
        limitador.registrar_falha("email:a")
    relogio.avancar(600)
    for _ in range(2):
        limitador.registrar_falha("email:a")
    relogio.avancar(400)  # as 3 primeiras (1000s atrás) já venceram; restam 2
    limitador.verificar("email:a", maximo=3)


def test_levanta_o_erro_escolhido_por_quem_chama():
    from app.core.exceptions import MuitosEnvios

    limitador, _ = _novo()
    for _ in range(5):
        limitador.registrar_falha("envio:1.2.3.4")
    with pytest.raises(MuitosEnvios):
        limitador.verificar("envio:1.2.3.4", maximo=5, erro=MuitosEnvios)
    # MuitosEnvios é filha de MuitasTentativas: o main.py a trata como 429.
    assert issubclass(MuitosEnvios, MuitasTentativas)

"""Testes da leitura e validação das variáveis de ambiente."""

from pathlib import Path

import pytest

from app.core.config import Configuracao, ConfiguracaoInvalida

CHAVE_OK = "k" * 40


def _config(monkeypatch, **variaveis):
    """Monta uma Configuracao só com as variáveis informadas (limpa as demais)."""
    for nome in ("DATABASE_URL", "SECRET_KEY", "TOKEN_HORAS", "ORIGENS_PERMITIDAS",
                 "COOKIE_SEGURO", "COOKIE_SAMESITE", "API_BASE_URL", "UPLOADS_DIR",
                 "RESEND_API_KEY", "EMAIL_REMETENTE", "FRONTEND_URL",
                 "REDEFINICAO_EXPIRA_MINUTOS", "SITE_URL", "SMTP_HOST",
                 "SMTP_PORTA", "SMTP_USUARIO", "SMTP_SENHA"):
        monkeypatch.delenv(nome, raising=False)
    for nome, valor in variaveis.items():
        monkeypatch.setenv(nome, valor)
    return Configuracao.do_ambiente()


def _basico(**extra):
    return {"DATABASE_URL": "sqlite:///./x.db", "SECRET_KEY": CHAVE_OK,
            "ORIGENS_PERMITIDAS": "http://localhost:5173", **extra}


def test_configuracao_completa_valida(monkeypatch):
    _config(monkeypatch, **_basico()).validar()


def test_chave_ausente_ou_curta_recusa(monkeypatch):
    with pytest.raises(ConfiguracaoInvalida, match="SECRET_KEY"):
        _config(monkeypatch, **_basico(SECRET_KEY="")).validar()
    with pytest.raises(ConfiguracaoInvalida, match="SECRET_KEY"):
        _config(monkeypatch, **_basico(SECRET_KEY="curta")).validar()


def test_origens_sao_limpas_e_listadas(monkeypatch):
    cfg = _config(monkeypatch, **_basico(ORIGENS_PERMITIDAS="http://a.com/, https://b.com ,"))
    assert cfg.origens == ("http://a.com", "https://b.com")


def test_origem_asterisco_ou_vazia_recusa(monkeypatch):
    with pytest.raises(ConfiguracaoInvalida, match="ORIGENS_PERMITIDAS"):
        _config(monkeypatch, **_basico(ORIGENS_PERMITIDAS="*")).validar()
    with pytest.raises(ConfiguracaoInvalida, match="ORIGENS_PERMITIDAS"):
        _config(monkeypatch, **_basico(ORIGENS_PERMITIDAS="")).validar()


def test_samesite_none_exige_cookie_seguro(monkeypatch):
    with pytest.raises(ConfiguracaoInvalida, match="COOKIE_SEGURO"):
        _config(monkeypatch, **_basico(COOKIE_SAMESITE="none")).validar()
    _config(monkeypatch, **_basico(COOKIE_SAMESITE="none", COOKIE_SEGURO="true")).validar()


def test_samesite_invalido_recusa(monkeypatch):
    with pytest.raises(ConfiguracaoInvalida, match="COOKIE_SAMESITE"):
        _config(monkeypatch, **_basico(COOKIE_SAMESITE="talvez")).validar()


def test_token_horas_precisa_ser_numero_entre_1_e_168(monkeypatch):
    with pytest.raises(ConfiguracaoInvalida, match="TOKEN_HORAS"):
        _config(monkeypatch, **_basico(TOKEN_HORAS="muitas"))
    with pytest.raises(ConfiguracaoInvalida, match="TOKEN_HORAS"):
        _config(monkeypatch, **_basico(TOKEN_HORAS="0")).validar()
    with pytest.raises(ConfiguracaoInvalida, match="TOKEN_HORAS"):
        _config(monkeypatch, **_basico(TOKEN_HORAS="999")).validar()
    assert _config(monkeypatch, **_basico()).token_horas == 8  # padrão


def test_banco_ausente_recusa(monkeypatch):
    with pytest.raises(ConfiguracaoInvalida, match="DATABASE_URL"):
        _config(monkeypatch, SECRET_KEY=CHAVE_OK, ORIGENS_PERMITIDAS="http://a.com").validar()


# ------------------------- e-mail dos lembretes (Dia 6) -------------------------
def _sem_smtp(monkeypatch):
    for nome in (
        "SMTP_HOST", "SMTP_PORTA", "SMTP_USUARIO", "SMTP_SENHA",
        "EMAIL_REMETENTE", "SITE_URL", "RESEND_API_KEY", "FRONTEND_URL",
        "REDEFINICAO_EXPIRA_MINUTOS",
    ):
        monkeypatch.delenv(nome, raising=False)


def test_sem_smtp_a_configuracao_continua_valida(monkeypatch):
    _sem_smtp(monkeypatch)
    cfg = _config(monkeypatch, **_basico())
    cfg.validar()
    assert cfg.smtp_host == "" and cfg.url_do_site == "http://localhost:5173"


def test_site_url_perde_a_barra_final_e_exige_http(monkeypatch):
    _sem_smtp(monkeypatch)
    assert _config(monkeypatch, **_basico(SITE_URL="https://site.com/")).url_do_site == "https://site.com"
    with pytest.raises(ConfiguracaoInvalida, match="SITE_URL"):
        _config(monkeypatch, **_basico(SITE_URL="site.com")).validar()


def test_smtp_sem_remetente_recusa(monkeypatch):
    _sem_smtp(monkeypatch)
    with pytest.raises(ConfiguracaoInvalida, match="EMAIL_REMETENTE"):
        _config(monkeypatch, **_basico(SMTP_HOST="smtp.x.com")).validar()
    _config(monkeypatch, **_basico(SMTP_HOST="smtp.x.com", EMAIL_REMETENTE="j@x.com")).validar()


def test_resend_exige_remetente_verificado(monkeypatch):
    with pytest.raises(ConfiguracaoInvalida, match="EMAIL_REMETENTE"):
        _config(monkeypatch, **_basico(RESEND_API_KEY="teste")).validar()
    _config(
        monkeypatch,
        **_basico(RESEND_API_KEY="teste", EMAIL_REMETENTE="contato@exemplo.com"),
    ).validar()


def test_chave_resend_nao_aparece_na_representacao_da_configuracao():
    config = Configuracao(
        secret_key="jwt-de-teste",
        smtp_senha="smtp-de-teste",
        resend_api_key="chave-de-teste",
    )
    representacao = repr(config)
    assert all(
        segredo not in representacao
        for segredo in ("jwt-de-teste", "smtp-de-teste", "chave-de-teste")
    )


def test_url_frontend_e_validada_e_normalizada(monkeypatch):
    cfg = _config(monkeypatch, **_basico(FRONTEND_URL="https://site.exemplo.com/"))
    assert cfg.url_do_frontend == "https://site.exemplo.com"
    with pytest.raises(ConfiguracaoInvalida, match="FRONTEND_URL"):
        _config(monkeypatch, **_basico(FRONTEND_URL="site.exemplo.com")).validar()


def test_validade_do_link_de_redefinicao_fica_entre_5_e_60_minutos(monkeypatch):
    with pytest.raises(ConfiguracaoInvalida, match="REDEFINICAO_EXPIRA_MINUTOS"):
        _config(monkeypatch, **_basico(REDEFINICAO_EXPIRA_MINUTOS="4")).validar()
    cfg = _config(monkeypatch, **_basico(REDEFINICAO_EXPIRA_MINUTOS="45"))
    cfg.validar()
    assert cfg.redefinicao_expira_minutos == 45


# ------------------------- produtos e fotos (Dia 7) -------------------------
def test_api_base_url_perde_a_barra_final_e_tem_padrao(monkeypatch):
    assert _config(monkeypatch, **_basico()).url_da_api == "http://localhost:8000"
    cfg = _config(monkeypatch, **_basico(API_BASE_URL="https://api.site.com/"))
    assert cfg.url_da_api == "https://api.site.com"


def test_api_base_url_exige_http(monkeypatch):
    with pytest.raises(ConfiguracaoInvalida, match="API_BASE_URL"):
        _config(monkeypatch, **_basico(API_BASE_URL="api.site.com")).validar()


def test_pasta_de_uploads_tem_padrao_e_aceita_outra(monkeypatch):
    assert str(_config(monkeypatch, **_basico()).pasta_de_uploads) == "uploads"
    assert _config(monkeypatch, **_basico(UPLOADS_DIR="/var/data/uploads")).pasta_de_uploads == Path("/var/data/uploads")

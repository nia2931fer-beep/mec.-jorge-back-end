"""Testes das fotos dos produtos (validar, guardar, apagar, montar a URL).

Não precisam de FastAPI nem de banco: o módulo trabalha só com bytes e pastas.
"""

import pytest

from app.core.exceptions import ImagemInvalida
from app.core.imagens import (
    TAMANHO_MAXIMO_BYTES,
    ArmazenamentoDeImagens,
    extensao_pela_assinatura,
)

# Os "primeiros bytes" mínimos de cada formato (o resto do arquivo não importa aqui).
JPG = b"\xff\xd8\xff\xe0" + b"0" * 40
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40
WEBP = b"RIFF\x00\x00\x00\x00WEBPVP8 " + b"0" * 40
PDF = b"%PDF-1.7 " + b"0" * 40


@pytest.fixture
def armazenamento(tmp_path):
    return ArmazenamentoDeImagens(tmp_path, "http://localhost:8000")


def _arquivos(tmp_path):
    return sorted((tmp_path / "products").glob("*"))


# ------------------------------ assinatura ------------------------------
def test_assinatura_reconhece_os_tres_formatos():
    assert extensao_pela_assinatura(JPG) == ".jpg"
    assert extensao_pela_assinatura(PNG) == ".png"
    assert extensao_pela_assinatura(WEBP) == ".webp"


def test_assinatura_recusa_pdf_vazio_e_riff_que_nao_e_webp():
    assert extensao_pela_assinatura(PDF) is None
    assert extensao_pela_assinatura(b"") is None
    assert extensao_pela_assinatura(b"RIFF\x00\x00\x00\x00WAVEfmt ") is None  # RIFF de áudio


# ------------------------------ salvar ------------------------------
def test_salvar_grava_o_arquivo_e_devolve_o_caminho_relativo(armazenamento, tmp_path):
    caminho = armazenamento.salvar("image/png", PNG)
    assert caminho.startswith("/uploads/products/") and caminho.endswith(".png")
    assert (tmp_path / "products" / caminho.rsplit("/", 1)[1]).read_bytes() == PNG


def test_salvar_cria_a_pasta_se_ela_nao_existir(tmp_path):
    ArmazenamentoDeImagens(tmp_path / "ainda" / "nao" / "existe", "http://x").salvar("image/jpeg", JPG)
    assert list((tmp_path / "ainda" / "nao" / "existe" / "products").glob("*.jpg"))


def test_dois_envios_nunca_usam_o_mesmo_nome(armazenamento):
    assert armazenamento.salvar("image/jpeg", JPG) != armazenamento.salvar("image/jpeg", JPG)


def test_a_extensao_vem_do_conteudo_e_nao_do_tipo_informado(armazenamento):
    # Um PNG que o navegador rotulou como JPEG (nome de arquivo trocado) é salvo como .png.
    assert armazenamento.salvar("image/jpeg", PNG).endswith(".png")


def test_tipo_nao_permitido_e_recusado(armazenamento, tmp_path):
    for tipo in ("application/pdf", "image/gif", "text/html", "", None):
        with pytest.raises(ImagemInvalida, match="JPG, PNG ou WebP"):
            armazenamento.salvar(tipo, JPG)
    assert _arquivos(tmp_path) == []  # nada foi gravado


def test_acima_de_2_mb_e_recusado_e_exatamente_2_mb_passa(armazenamento):
    exato = JPG + b"0" * (TAMANHO_MAXIMO_BYTES - len(JPG))
    assert len(exato) == TAMANHO_MAXIMO_BYTES
    armazenamento.salvar("image/jpeg", exato)  # no limite: passa
    with pytest.raises(ImagemInvalida, match="2 MB"):
        armazenamento.salvar("image/jpeg", exato + b"0")


def test_pdf_com_tipo_de_imagem_e_recusado_pelo_conteudo(armazenamento, tmp_path):
    with pytest.raises(ImagemInvalida, match="não é uma imagem"):
        armazenamento.salvar("image/jpeg", PDF)
    with pytest.raises(ImagemInvalida):
        armazenamento.salvar("image/png", b"")
    assert _arquivos(tmp_path) == []


# ------------------------------ apagar ------------------------------
def test_apagar_remove_o_arquivo(armazenamento, tmp_path):
    caminho = armazenamento.salvar("image/webp", WEBP)
    armazenamento.apagar(caminho)
    assert _arquivos(tmp_path) == []


def test_apagar_o_que_nao_existe_ou_esta_vazio_nao_falha(armazenamento):
    armazenamento.apagar("/uploads/products/nao-existe.jpg")
    armazenamento.apagar("")


def test_apagar_so_mexe_na_pasta_de_fotos(armazenamento, tmp_path):
    de_fora = tmp_path / "segredo.txt"
    de_fora.write_text("não apague")
    armazenamento.apagar("/uploads/products/../segredo.txt")  # tentativa de sair da pasta
    armazenamento.apagar("../segredo.txt")
    armazenamento.apagar("http://outro-site.com/uploads/products/x.jpg")
    assert de_fora.exists()


# ------------------------------ url ------------------------------
def test_url_junta_o_endereco_da_api_ao_caminho(armazenamento):
    assert armazenamento.url("/uploads/products/a.jpg") == "http://localhost:8000/uploads/products/a.jpg"


def test_url_sem_foto_e_vazia_e_link_externo_fica_como_esta(armazenamento):
    assert armazenamento.url("") == ""
    assert armazenamento.url("https://cdn.site.com/a.jpg") == "https://cdn.site.com/a.jpg"


def test_url_ignora_barra_sobrando_no_endereco_da_api(tmp_path):
    assert ArmazenamentoDeImagens(tmp_path, "https://api.com/").url("/uploads/products/a.jpg") == "https://api.com/uploads/products/a.jpg"


# ------------------------------ subpasta (Dia 10) ------------------------------
def test_subpasta_news_guarda_em_uploads_news_e_so_apaga_o_que_e_dela(tmp_path):
    novidades = ArmazenamentoDeImagens(tmp_path, "http://x", "news")
    produtos = ArmazenamentoDeImagens(tmp_path, "http://x")  # padrão: products

    caminho = novidades.salvar("image/png", PNG)
    assert caminho.startswith("/uploads/news/")
    assert len(list((tmp_path / "news").glob("*.png"))) == 1

    # O guardião de produtos NÃO pode apagar uma foto de novidade (prefixo diferente)...
    produtos.apagar(caminho)
    assert len(list((tmp_path / "news").glob("*.png"))) == 1
    # ...e o das novidades pode.
    novidades.apagar(caminho)
    assert list((tmp_path / "news").glob("*.png")) == []

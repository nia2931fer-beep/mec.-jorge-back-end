"""Testes das regras do Instagram sem internet: normalização, buscador falso e cache."""

import io
import json
from urllib.error import HTTPError, URLError

import pytest

from app.core.exceptions import InstagramIndisponivel
from app.core.instagram import BuscadorNaApi, Post, normalizar_posts, renovar_token
from app.services.instagram import InstagramServico

PERFIL = "https://www.instagram.com/mecanico_jorge_pa/"


def item(**extra):
    base = {
        "id": "1",
        "media_type": "IMAGE",
        "media_url": "https://cdn/foto.jpg",
        "permalink": "https://www.instagram.com/p/AAA/",
        "caption": "Troca de óleo",
        "timestamp": "2026-12-01T14:30:00+0000",
    }
    base.update(extra)
    return base


# ------------------------------ normalizar_posts ------------------------------
def test_foto_normal():
    [post] = normalizar_posts({"data": [item()]})
    assert post.tipo == "imagem" and post.imagem == "https://cdn/foto.jpg"
    assert post.publicado_em.year == 2026


def test_video_usa_a_capa():
    [post] = normalizar_posts({"data": [item(media_type="VIDEO", media_url="https://cdn/v.mp4", thumbnail_url="https://cdn/capa.jpg")]})
    assert post.tipo == "video" and post.imagem == "https://cdn/capa.jpg"


def test_video_sem_capa_e_descartado():
    assert normalizar_posts({"data": [item(media_type="VIDEO", media_url="https://cdn/v.mp4")]}) == []


def test_album_usa_a_primeira_foto():
    [post] = normalizar_posts({"data": [item(media_type="CAROUSEL_ALBUM")]})
    assert post.tipo == "album"


def test_descarta_tipo_desconhecido_sem_link_e_sem_id():
    dados = [item(media_type="HOLOGRAMA"), item(permalink=""), item(id=""), "lixo", item(id="9")]
    assert [p.id for p in normalizar_posts({"data": dados})] == ["9"]


def test_legenda_longa_e_cortada_e_sem_quebra_de_linha():
    [post] = normalizar_posts({"data": [item(caption="linha um\n\nlinha   dois " + "x" * 300)]})
    assert "\n" not in post.legenda and len(post.legenda) <= 140 and post.legenda.endswith("…")


def test_sem_legenda_e_data_ruim():
    [post] = normalizar_posts({"data": [item(caption=None, timestamp="ontem")]})
    assert post.legenda == "" and post.publicado_em is None


@pytest.mark.parametrize("resposta", [None, [], {}, {"data": "x"}, {"error": {"message": "x"}}])
def test_resposta_estranha_levanta_indisponivel(resposta):
    with pytest.raises(InstagramIndisponivel):
        normalizar_posts(resposta)


def test_ordem_do_instagram_e_mantida():
    ids = [p.id for p in normalizar_posts({"data": [item(id="3"), item(id="2"), item(id="1")]})]
    assert ids == ["3", "2", "1"]


# ------------------------------ buscador (HTTP falso) ------------------------------
class RespostaFalsa:
    def __init__(self, corpo: bytes):
        self._corpo = corpo

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self._corpo


def test_buscador_monta_a_url_e_le_a_resposta():
    pedidos = []

    def abrir(pedido, timeout):
        pedidos.append(pedido.full_url)
        return RespostaFalsa(json.dumps({"data": [item()]}).encode())

    posts = BuscadorNaApi("SEGREDO", 5, abrir).buscar()
    assert len(posts) == 1
    assert pedidos[0].startswith("https://graph.instagram.com/me/media?")
    assert "limit=5" in pedidos[0] and "access_token=SEGREDO" in pedidos[0]


def test_http_error_nao_vaza_o_token():
    def abrir(pedido, timeout):
        raise HTTPError(pedido.full_url, 400, "Bad", {}, io.BytesIO(b""))

    with pytest.raises(InstagramIndisponivel) as erro:
        BuscadorNaApi("SEGREDO", 5, abrir).buscar()
    assert "SEGREDO" not in str(erro.value) and "400" in str(erro.value)


@pytest.mark.parametrize("falha", [URLError("sem rede"), TimeoutError(), OSError("x")])
def test_falha_de_rede(falha):
    def abrir(pedido, timeout):
        raise falha

    with pytest.raises(InstagramIndisponivel):
        BuscadorNaApi("t", 5, abrir).buscar()


def test_corpo_que_nao_e_json():
    with pytest.raises(InstagramIndisponivel):
        BuscadorNaApi("t", 5, lambda p, timeout: RespostaFalsa(b"<html>")).buscar()


def test_renovar_token():
    corpo = json.dumps({"access_token": "NOVO", "token_type": "bearer", "expires_in": 5184000}).encode()
    assert renovar_token("VELHO", lambda url, timeout: RespostaFalsa(corpo)) == ("NOVO", 5184000)


def test_renovar_token_recusado_ou_estranho():
    def recusa(url, timeout):
        raise HTTPError(url, 400, "x", {}, io.BytesIO(b""))

    with pytest.raises(InstagramIndisponivel):
        renovar_token("VELHO", recusa)
    with pytest.raises(InstagramIndisponivel):
        renovar_token("VELHO", lambda url, timeout: RespostaFalsa(b"{}"))


# ------------------------------ serviço: cache ------------------------------
class BuscadorContador:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = 0

    def buscar(self):
        self.chamadas += 1
        resposta = self.respostas.pop(0)
        if isinstance(resposta, Exception):
            raise resposta
        return resposta


class Relogio:
    def __init__(self):
        self.agora = 1000.0

    def __call__(self):
        return self.agora


def post(id_):
    return Post(id_, "imagem", "i", "l", "", None)


def test_sem_token_nao_configurado():
    resultado = InstagramServico(None, PERFIL, 600).obter()
    assert resultado.configurado is False and resultado.posts == [] and resultado.perfil_url == PERFIL


def test_cache_evita_nova_chamada_e_expira():
    relogio = Relogio()
    buscador = BuscadorContador([[post("1")], [post("2")]])
    servico = InstagramServico(buscador, PERFIL, 600, relogio)
    assert servico.obter().posts[0].id == "1"
    relogio.agora += 599
    assert servico.obter().posts[0].id == "1" and buscador.chamadas == 1
    relogio.agora += 2
    assert servico.obter().posts[0].id == "2" and buscador.chamadas == 2


def test_se_o_instagram_falha_mostra_o_ultimo_bom():
    relogio = Relogio()
    buscador = BuscadorContador([[post("1")], InstagramIndisponivel("fora"), [post("3")]])
    servico = InstagramServico(buscador, PERFIL, 600, relogio)
    servico.obter()
    relogio.agora += 700
    assert servico.obter().posts[0].id == "1"          # falhou: segue com o antigo
    relogio.agora += 30
    servico.obter()
    assert buscador.chamadas == 2                       # espera ~60 s antes de tentar de novo
    relogio.agora += 40
    assert servico.obter().posts[0].id == "3"


def test_falha_logo_de_cara_devolve_lista_vazia_sem_quebrar():
    servico = InstagramServico(BuscadorContador([InstagramIndisponivel("fora")]), PERFIL, 600, Relogio())
    resultado = servico.obter()
    assert resultado.posts == [] and resultado.configurado is True

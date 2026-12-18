"""Testes da rota GET /instagram/posts (serviço trocado por um falso, sem internet)."""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("bcrypt")
pytest.importorskip("httpx")

from app.api.dependencies import obter_instagram_servico  # noqa: E402
from app.core.instagram import Post  # noqa: E402
from app.main import app  # noqa: E402
from app.services.instagram import InstagramServico  # noqa: E402

PERFIL = "https://www.instagram.com/mecanico_jorge_pa/"


class Buscador:
    def __init__(self, posts):
        self.posts = posts

    def buscar(self):
        return self.posts


def usar(buscador):
    app.dependency_overrides[obter_instagram_servico] = lambda: InstagramServico(buscador, PERFIL, 600)


def test_rota_e_publica_e_devolve_camel_case(cliente):
    usar(Buscador([Post("1", "video", "https://cdn/c.jpg", "https://ig/p/1", "Troca de óleo", None)]))
    resposta = cliente.get("/instagram/posts")
    assert resposta.status_code == 200
    assert "max-age=300" in resposta.headers["cache-control"]
    corpo = resposta.json()
    assert corpo["configurado"] is True and corpo["perfilUrl"] == PERFIL
    assert corpo["posts"][0] == {
        "id": "1", "tipo": "video", "imagem": "https://cdn/c.jpg",
        "link": "https://ig/p/1", "legenda": "Troca de óleo", "publicadoEm": None,
    }


def test_sem_token_responde_200_nao_configurado(cliente):
    usar(None)
    corpo = cliente.get("/instagram/posts").json()
    assert corpo["configurado"] is False and corpo["posts"] == []
    assert corpo["perfilUrl"] == PERFIL

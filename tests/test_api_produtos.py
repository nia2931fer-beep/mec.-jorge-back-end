"""Testes da API de produtos, de ponta a ponta (banco em memória, fotos em pasta temporária).

Se alguma biblioteca da API não estiver instalada, o arquivo inteiro é pulado.
"""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("bcrypt")
pytest.importorskip("httpx")
pytest.importorskip("multipart")  # python-multipart: necessária para receber a foto

from tests.ajudantes import cadastrar, entrar, entrar_como_admin  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40
JPG = b"\xff\xd8\xff\xe0" + b"0" * 40
VELA = {"name": "Vela de ignição", "brand": "NGK", "category": "Elétrica", "description": "Jogo com 4 velas."}
CAMPOS_PUBLICOS = {"id", "name", "brand", "category", "section", "description", "image"}


def pasta_das_fotos():
    from app.core.config import obter_configuracao

    return obter_configuracao().pasta_de_uploads / "products"


def foto(conteudo=PNG, nome="foto.png", tipo="image/png"):
    return {"file": (nome, conteudo, tipo)}


def criar(cliente, **mudancas):
    """Cadastra um produto (o cliente precisa estar logado como admin) e devolve o JSON."""
    resposta = cliente.post("/products", json={**VELA, **mudancas})
    assert resposta.status_code == 201
    return resposta.json()


@pytest.fixture
def admin(cliente):
    entrar_como_admin(cliente)
    return cliente


# ------------------------------ leitura pública ------------------------------
def test_lista_publica_e_um_array_puro_com_os_campos_do_front(admin):
    criar(admin)
    resposta = admin.get("/products")
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert isinstance(corpo, list)  # nada de {"itens": [...]}: o front espera um array
    assert set(corpo[0]) == CAMPOS_PUBLICOS


def test_lista_publica_funciona_sem_login_e_vazia_e_uma_lista_vazia(cliente):
    resposta = cliente.get("/products")
    assert resposta.status_code == 200 and resposta.json() == []


# ------------------------------ cadastro ------------------------------
def test_cadastro_exige_login_e_perfil_admin(cliente):
    assert cliente.post("/products", json=VELA).status_code == 401
    cadastrar(cliente)
    entrar(cliente)  # cliente comum, não admin
    assert cliente.post("/products", json=VELA).status_code == 403


def test_sem_login_vence_dado_invalido(cliente):
    # A dependência de admin é resolvida antes do corpo: sem login é 401 mesmo com dados ruins.
    assert cliente.post("/products", json={"name": ""}).status_code == 401


def test_cadastro_devolve_201_sem_foto_e_ativo(admin):
    resposta = admin.post("/products", json=VELA)
    assert resposta.status_code == 201
    produto = resposta.json()
    assert produto["image"] == "" and produto["active"] is True
    assert produto["name"] == "Vela de ignição"


def test_cadastro_tira_espacos_e_completa_marca(admin):
    produto = criar(admin, name="  Vela  ", category="Elétrica ", brand="")
    assert produto["name"] == "Vela" and produto["category"] == "Elétrica"
    assert produto["brand"] == "A definir"


def test_cadastro_com_dado_invalido_da_422_em_portugues(admin):
    resposta = admin.post("/products", json={"name": ""})
    assert resposta.status_code == 422
    assert "'nome'" in resposta.json()["detail"] or "'categoria'" in resposta.json()["detail"]
    resposta = admin.post("/products", json={"name": "   ", "category": "X"})
    assert resposta.status_code == 422


def test_cadastro_nao_aceita_preco(admin):
    produto = criar(admin, preco=10)  # campo desconhecido é ignorado, nunca gravado
    assert "preco" not in produto and "price" not in produto


# ------------------------------ esconder e reativar ------------------------------
def test_esconder_tira_da_lista_publica_mas_nao_do_painel(admin):
    ids = [criar(admin, name=f"Produto {n}")["id"] for n in range(3)]
    assert admin.delete(f"/products/{ids[1]}").status_code == 204
    assert [p["id"] for p in admin.get("/products").json()] == [ids[0], ids[2]]
    todos = admin.get("/products/all").json()
    assert [p["id"] for p in todos] == ids
    assert [p["active"] for p in todos] == [True, False, True]


def test_put_com_active_true_traz_o_produto_de_volta(admin):
    produto_id = criar(admin)["id"]
    admin.delete(f"/products/{produto_id}")
    resposta = admin.put(f"/products/{produto_id}", json={"active": True})
    assert resposta.status_code == 200 and resposta.json()["active"] is True
    assert [p["id"] for p in admin.get("/products").json()] == [produto_id]


def test_rotas_de_admin_recusam_visitante_e_cliente(cliente):
    assert cliente.get("/products/all").status_code == 401
    assert cliente.delete("/products/1").status_code == 401
    assert cliente.put("/products/1", json={"name": "X"}).status_code == 401
    cadastrar(cliente)
    entrar(cliente)
    assert cliente.get("/products/all").status_code == 403
    assert cliente.delete("/products/1").status_code == 403


# ------------------------------ edição ------------------------------
def test_put_altera_so_o_que_foi_enviado(admin):
    produto_id = criar(admin)["id"]
    produto = admin.put(f"/products/{produto_id}", json={"description": "Nova descrição"}).json()
    assert produto["description"] == "Nova descrição"
    assert produto["name"] == "Vela de ignição" and produto["brand"] == "NGK"


def test_put_com_valor_invalido_da_422_e_nao_altera(admin):
    produto_id = criar(admin)["id"]
    assert admin.put(f"/products/{produto_id}", json={"name": None}).status_code == 422
    assert admin.put(f"/products/{produto_id}", json={"name": "  "}).status_code == 422
    assert admin.put(f"/products/{produto_id}", json={"active": None}).status_code == 422
    assert admin.get("/products").json()[0]["name"] == "Vela de ignição"  # nada mudou


def test_produto_inexistente_da_404(admin):
    assert admin.put("/products/9999", json={"name": "X"}).status_code == 404
    assert admin.delete("/products/9999").status_code == 404
    assert admin.post("/products/9999/image", files=foto()).status_code == 404
    assert admin.put("/products/9999", json={"name": "X"}).json()["detail"] == "Produto não encontrado."


# ------------------------------ fotos ------------------------------
def test_foto_valida_vira_url_completa_e_o_arquivo_e_servido(admin):
    produto_id = criar(admin)["id"]
    resposta = admin.post(f"/products/{produto_id}/image", files=foto())
    assert resposta.status_code == 200
    url = resposta.json()["image"]
    assert url.startswith("http://testserver/uploads/products/") and url.endswith(".png")
    # E o endereço funciona de verdade: o StaticFiles devolve os mesmos bytes.
    assert admin.get(url.removeprefix("http://testserver")).content == PNG
    # A foto também aparece na lista pública.
    assert admin.get("/products").json()[0]["image"] == url


def test_trocar_a_foto_apaga_a_antiga(admin):
    produto_id = criar(admin)["id"]
    antiga = admin.post(f"/products/{produto_id}/image", files=foto()).json()["image"]
    nova = admin.post(f"/products/{produto_id}/image", files=foto(JPG, "x.jpg", "image/jpeg")).json()["image"]
    assert antiga != nova
    assert not (pasta_das_fotos() / antiga.rsplit("/", 1)[1]).exists()
    assert (pasta_das_fotos() / nova.rsplit("/", 1)[1]).exists()


def test_foto_recusada_mantem_a_antiga(admin):
    produto_id = criar(admin)["id"]
    boa = admin.post(f"/products/{produto_id}/image", files=foto()).json()["image"]
    ruim = admin.post(f"/products/{produto_id}/image", files=foto(b"%PDF-1.7 x", "a.pdf", "application/pdf"))
    assert ruim.status_code == 400
    assert admin.get("/products").json()[0]["image"] == boa
    assert (pasta_das_fotos() / boa.rsplit("/", 1)[1]).exists()


def test_foto_invalida_da_400(admin):
    produto_id = criar(admin)["id"]
    rota = f"/products/{produto_id}/image"
    # tipo errado
    assert admin.post(rota, files=foto(b"%PDF-1.7 x", "a.pdf", "application/pdf")).status_code == 400
    # diz ser JPEG mas é um PDF por dentro
    assert admin.post(rota, files=foto(b"%PDF-1.7 x", "a.jpg", "image/jpeg")).status_code == 400
    # passa de 2 MB
    grande = JPG + b"0" * (2 * 1024 * 1024)
    resposta = admin.post(rota, files=foto(grande, "g.jpg", "image/jpeg"))
    assert resposta.status_code == 400 and resposta.json()["detail"] == "A imagem passa de 2 MB."


def test_envio_sem_o_campo_file_da_422_citando_a_foto(admin):
    produto_id = criar(admin)["id"]
    resposta = admin.post(f"/products/{produto_id}/image", data={"outro": "x"})
    assert resposta.status_code == 422 and "foto" in resposta.json()["detail"]


def test_foto_exige_login_de_admin(cliente):
    assert cliente.post("/products/1/image", files=foto()).status_code == 401
    cadastrar(cliente)
    entrar(cliente)
    assert cliente.post("/products/1/image", files=foto()).status_code == 403


# ------------------------------ seed e entidade ------------------------------
def test_seed_cria_os_6_produtos_e_nao_duplica(cliente):
    from app.db.database import SessionLocal
    from scripts.carregar_produtos import carregar

    with SessionLocal() as sessao:
        assert carregar(sessao) == 6
        assert carregar(sessao) == 0  # segunda vez: não faz nada
    lista = cliente.get("/products").json()
    assert len(lista) == 6 and lista[0]["name"] == "Filtro de óleo"
    assert lista[0]["image"] == "http://testserver/uploads/products/filtro-oleo.jpg"


def test_entidade_recusa_nome_vazio_e_active_que_nao_e_booleano():
    from app.core.exceptions import ValorInvalido
    from app.models import Produto

    with pytest.raises(ValorInvalido):
        Produto(name="  ", category="X")
    produto = Produto(name="X", category="Y")
    with pytest.raises(ValorInvalido):
        produto.atualizar(active=None)
    with pytest.raises(ValorInvalido, match="não pode ser alterado"):
        produto.atualizar(image="/uploads/products/a.jpg")  # a foto só muda pela rota de envio


# ------------------------------ página de detalhe (Dia 8) ------------------------------
def test_detalhe_publico_devolve_um_produto_com_os_campos_do_front(admin):
    produto_id = criar(admin)["id"]
    admin.post(f"/products/{produto_id}/image", files=foto())
    admin.post("/auth/logout")  # visitante: sem login
    resposta = admin.get(f"/products/{produto_id}")
    assert resposta.status_code == 200
    produto = resposta.json()
    assert set(produto) == CAMPOS_PUBLICOS  # sem "active": é a saída pública
    assert produto["name"] == "Vela de ignição" and produto["brand"] == "NGK"
    assert produto["image"].startswith("http://testserver/uploads/products/")


def test_detalhe_de_produto_escondido_ou_inexistente_da_404_para_o_visitante(admin):
    produto_id = criar(admin)["id"]
    admin.delete(f"/products/{produto_id}")  # esconde
    assert admin.get(f"/products/{produto_id}").status_code == 404
    assert admin.get("/products/9999").status_code == 404
    assert admin.get("/products/9999").json()["detail"] == "Produto não encontrado."
    # O admin continua vendo o escondido pela lista do painel (e pode reativar).
    assert [p["id"] for p in admin.get("/products/all").json()] == [produto_id]


def test_detalhe_volta_a_existir_quando_o_produto_e_reativado(admin):
    produto_id = criar(admin)["id"]
    admin.delete(f"/products/{produto_id}")
    admin.put(f"/products/{produto_id}", json={"active": True})
    assert admin.get(f"/products/{produto_id}").status_code == 200


def test_all_nao_e_confundido_com_um_id(cliente):
    # "/products/all" é a rota do painel (exige admin): sem login é 401, nunca 422 de "id inválido".
    assert cliente.get("/products/all").status_code == 401
    # Um id que não é número é recusado com mensagem em português.
    assert cliente.get("/products/abc").status_code == 422


# ------------------------------ seção (Dia 14) ------------------------------
def test_produto_sem_secao_fica_em_outros(admin):
    assert admin.post("/products", json=VELA).json()["section"] == "Outros"


def test_cadastro_com_secao_e_listagem_publica(admin):
    admin.post("/products", json={**VELA, "section": "  Óleos   de motor "})
    publico = admin.get("/products").json()
    assert publico[0]["section"] == "Óleos de motor"  # espaços sobrando são limpos


def test_edicao_troca_a_secao_e_secao_vazia_vira_outros(admin):
    produto = admin.post("/products", json={**VELA, "section": "Elétrica"}).json()
    assert admin.put(f"/products/{produto['id']}", json={"section": "Fluidos"}).json()["section"] == "Fluidos"
    assert admin.put(f"/products/{produto['id']}", json={"section": "  "}).json()["section"] == "Outros"


def test_secao_grande_demais_e_422(admin):
    resposta = admin.post("/products", json={**VELA, "section": "x" * 61})
    assert resposta.status_code == 422
    assert "seção" in resposta.json()["detail"]

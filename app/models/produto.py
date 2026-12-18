"""Entidade Produto: um item do catálogo do site.

REGRA DO CLIENTE: sem preço e sem pedido. Nenhuma camada tem campo de preço.

Os nomes dos campos (name, brand, category, description, image) são EM INGLÊS de
propósito: são exatamente os que o front-end já lê. Mudar um deles quebraria a tela.
"""

from __future__ import annotations

from sqlalchemy import Boolean, Column, DateTime, Integer, String, true
from sqlalchemy.orm import validates

from app.core.datas import agora_utc
from app.core.exceptions import ValorInvalido
from app.core.secoes import SECAO_PADRAO
from app.db.database import Base

TAMANHO_MAXIMO_NOME = 120
TAMANHO_MAXIMO_MARCA = 60
TAMANHO_MAXIMO_CATEGORIA = 60
TAMANHO_MAXIMO_SECAO = 60
TAMANHO_MAXIMO_DESCRICAO = 500
MARCA_PADRAO = "A definir"

# Campos que o admin pode alterar pelo PUT (a imagem tem rota própria; o id e a data, nunca).
CAMPOS_EDITAVEIS = ("name", "brand", "category", "section", "description", "active")


class Produto(Base):
    """Produto do catálogo."""

    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(TAMANHO_MAXIMO_NOME), nullable=False)
    brand = Column(String(TAMANHO_MAXIMO_MARCA), nullable=False, default=MARCA_PADRAO)
    # index=True: o site filtra por categoria, então vale a pena o banco indexar.
    category = Column(String(TAMANHO_MAXIMO_CATEGORIA), nullable=False, index=True)
    # Seção = a "prateleira" da página Produtos (Dia 14). Diferente da categoria: veja app/core/secoes.py.
    # server_default: o banco preenche "Outros" nos produtos que já existiam quando a coluna é criada.
    section = Column(String(TAMANHO_MAXIMO_SECAO), nullable=False, default=SECAO_PADRAO, server_default=SECAO_PADRAO, index=True)
    description = Column(String(TAMANHO_MAXIMO_DESCRICAO), nullable=False, default="")
    # Caminho RELATIVO da foto, ex.: "/uploads/products/abc123.jpg". Vazio = sem foto.
    image = Column(String(255), nullable=False, default="")
    # False = escondido do site, sem apagar do banco (dá para reativar).
    active = Column(Boolean, nullable=False, default=True, server_default=true(), index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=agora_utc)

    def __init__(
        self,
        *,
        name: str,
        category: str,
        brand: str | None = MARCA_PADRAO,
        section: str | None = SECAO_PADRAO,
        description: str | None = "",
        image: str = "",
        active: bool = True,
    ) -> None:
        """Cria um produto novo. Os validadores abaixo rodam em cada atribuição."""
        self.name = name
        self.category = category
        self.section = section
        self.brand = brand
        self.description = description
        self.image = image or ""
        self.active = active

    # ------------------------------ comportamentos ------------------------------
    def esconder(self) -> None:
        """Tira o produto do site, sem apagá-lo."""
        self.active = False

    def reativar(self) -> None:
        """Devolve o produto ao site."""
        self.active = True

    def definir_imagem(self, caminho: str) -> None:
        """Troca o caminho da foto."""
        self.image = caminho

    def atualizar(self, **campos: object) -> None:
        """Altera SÓ os campos informados (os demais ficam como estão).

        Aceita apenas os de CAMPOS_EDITAVEIS: um campo estranho é recusado em vez de
        ser ignorado em silêncio.
        """
        for nome, valor in campos.items():
            if nome not in CAMPOS_EDITAVEIS:
                raise ValorInvalido(f"O campo '{nome}' não pode ser alterado.")
            setattr(self, nome, valor)  # passa pelo @validates do campo

    # ------------------------------ validações ------------------------------
    @staticmethod
    def _texto_obrigatorio(valor: object, rotulo: str, maximo: int) -> str:
        """Texto sem espaços nas pontas, com 1 a `maximo` caracteres."""
        texto = valor.strip() if isinstance(valor, str) else ""
        if not texto:
            raise ValorInvalido(f"Informe o {rotulo} do produto.")
        if len(texto) > maximo:
            raise ValorInvalido(f"O {rotulo} pode ter no máximo {maximo} caracteres.")
        return texto

    @validates("name")
    def _validar_name(self, _campo: str, valor: str) -> str:
        return self._texto_obrigatorio(valor, "nome", TAMANHO_MAXIMO_NOME)

    @validates("category")
    def _validar_category(self, _campo: str, valor: str) -> str:
        # O strip evita as categorias "Filtros" e "Filtros " aparecendo duas vezes nos filtros do site.
        return self._texto_obrigatorio(valor, "categoria", TAMANHO_MAXIMO_CATEGORIA)

    @validates("section")
    def _validar_section(self, _campo: str, valor: str | None) -> str:
        secao = " ".join((valor or "").split())  # tira espaços das pontas E repetidos no meio
        if len(secao) > TAMANHO_MAXIMO_SECAO:
            raise ValorInvalido(f"A seção pode ter no máximo {TAMANHO_MAXIMO_SECAO} caracteres.")
        return secao or SECAO_PADRAO  # seção vazia vira "Outros"

    @validates("brand")
    def _validar_brand(self, _campo: str, valor: str | None) -> str:
        marca = (valor or "").strip()
        if len(marca) > TAMANHO_MAXIMO_MARCA:
            raise ValorInvalido(f"A marca pode ter no máximo {TAMANHO_MAXIMO_MARCA} caracteres.")
        return marca or MARCA_PADRAO  # marca vazia vira "A definir"

    @validates("description")
    def _validar_description(self, _campo: str, valor: str | None) -> str:
        descricao = (valor or "").strip()
        if len(descricao) > TAMANHO_MAXIMO_DESCRICAO:
            raise ValorInvalido(
                f"A descrição pode ter no máximo {TAMANHO_MAXIMO_DESCRICAO} caracteres."
            )
        return descricao

    @validates("active")
    def _validar_active(self, _campo: str, valor: object) -> bool:
        # Só verdadeiro/falso de verdade: um "null" enviado por engano não pode esconder o produto.
        if not isinstance(valor, bool):
            raise ValorInvalido("O campo 'active' precisa ser verdadeiro ou falso.")
        return valor

    def __repr__(self) -> str:
        return f"<Produto id={self.id} name={self.name!r} active={self.active}>"

"""Entidade ServicoDaOficina: um serviço que a oficina oferece (Troca de óleo, Freios...).

ATENÇÃO AO NOME: já existe `app/core/servicos.py` com o enum `Servico` (os tipos usados
pelos LEMBRETES de troca/revisão). São coisas diferentes e independentes:
  - `Servico`          -> lista fixa do sistema, usada para calcular lembretes.
  - `ServicoDaOficina` -> o que aparece na página "Serviços" do site e que o ADMIN edita.
Por isso a classe tem outro nome: assim ninguém confunde uma com a outra.

Os nomes dos campos (title, description, icon) são em inglês de propósito: o front
já usa esses nomes em services.data.js.
"""

from __future__ import annotations

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text, true
from sqlalchemy.orm import validates

from app.core.datas import agora_utc
from app.core.exceptions import ValorInvalido
from app.db.database import Base

TAMANHO_MAXIMO_TITULO = 120
TAMANHO_MAXIMO_DESCRICAO = 500      # texto curto do card
TAMANHO_MAXIMO_DETALHES = 4000      # texto longo da tela "Saiba mais"

# Ícones que o admin pode escolher. O front tem uma tabela com os MESMOS nomes
# (shared/serviceIcons.js) que troca o nome pelo desenho. Para ter um ícone novo:
# acrescente o nome aqui E lá. O banco guarda só o nome, nunca o desenho.
ICONES_PERMITIDOS = (
    "wrench",
    "droplets",
    "circle-dot",
    "scan-search",
    "zap",
    "arrow-down-up",
    "settings",
    "gauge",
    "car",
    "battery-charging",
)
ICONE_PADRAO = "wrench"

CAMPOS_EDITAVEIS = ("title", "description", "details", "icon", "active")


class ServicoDaOficina(Base):
    """Serviço oferecido pela oficina."""

    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(TAMANHO_MAXIMO_TITULO), nullable=False)
    description = Column(String(TAMANHO_MAXIMO_DESCRICAO), nullable=False, default="")
    # Text (e não String): é um texto longo, "como o serviço é feito".
    details = Column(Text, nullable=False, default="")
    icon = Column(String(30), nullable=False, default=ICONE_PADRAO)
    # False = escondido do site, sem apagar do banco (igual aos produtos).
    active = Column(Boolean, nullable=False, default=True, server_default=true(), index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=agora_utc)

    def __init__(
        self,
        *,
        title: str,
        description: str | None = "",
        details: str | None = "",
        icon: str | None = ICONE_PADRAO,
        active: bool = True,
    ) -> None:
        """Cria um serviço novo. Os validadores abaixo rodam em cada atribuição."""
        self.title = title
        self.description = description
        self.details = details
        self.icon = icon
        self.active = active

    # ------------------------------ comportamentos ------------------------------
    def esconder(self) -> None:
        """Tira o serviço do site, sem apagá-lo."""
        self.active = False

    def reativar(self) -> None:
        """Devolve o serviço ao site."""
        self.active = True

    def atualizar(self, **campos: object) -> None:
        """Altera SÓ os campos informados. Campo fora de CAMPOS_EDITAVEIS é recusado."""
        for nome, valor in campos.items():
            if nome not in CAMPOS_EDITAVEIS:
                raise ValorInvalido(f"O campo '{nome}' não pode ser alterado.")
            setattr(self, nome, valor)  # passa pelo @validates do campo

    # ------------------------------ validações ------------------------------
    @validates("title")
    def _validar_title(self, _campo: str, valor: str) -> str:
        titulo = valor.strip() if isinstance(valor, str) else ""
        if not titulo:
            raise ValorInvalido("Informe o título do serviço.")
        if len(titulo) > TAMANHO_MAXIMO_TITULO:
            raise ValorInvalido(f"O título pode ter no máximo {TAMANHO_MAXIMO_TITULO} caracteres.")
        return titulo

    @validates("description")
    def _validar_description(self, _campo: str, valor: str | None) -> str:
        texto = (valor or "").strip()
        if len(texto) > TAMANHO_MAXIMO_DESCRICAO:
            raise ValorInvalido(
                f"A descrição pode ter no máximo {TAMANHO_MAXIMO_DESCRICAO} caracteres."
            )
        return texto

    @validates("details")
    def _validar_details(self, _campo: str, valor: str | None) -> str:
        texto = (valor or "").strip()
        if len(texto) > TAMANHO_MAXIMO_DETALHES:
            raise ValorInvalido(
                f"Os detalhes podem ter no máximo {TAMANHO_MAXIMO_DETALHES} caracteres."
            )
        return texto

    @validates("icon")
    def _validar_icon(self, _campo: str, valor: str | None) -> str:
        icone = (valor or "").strip() or ICONE_PADRAO  # vazio = ícone padrão
        if icone not in ICONES_PERMITIDOS:
            raise ValorInvalido("Escolha um ícone da lista.")
        return icone

    @validates("active")
    def _validar_active(self, _campo: str, valor: object) -> bool:
        if not isinstance(valor, bool):
            raise ValorInvalido("O campo 'active' precisa ser verdadeiro ou falso.")
        return valor

    def __repr__(self) -> str:
        return f"<ServicoDaOficina id={self.id} title={self.title!r} active={self.active}>"

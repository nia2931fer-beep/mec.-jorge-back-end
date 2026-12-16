"""Entidade MovimentoDeCaixa: um lançamento do caixa da oficina.

Exemplos: "abertura de caixa R$ 60", "saída R$ 10 (compra de café)", "fechamento R$ 200".

DECISÕES DE DESENHO (explique na apresentação):
  - O dinheiro é guardado em CENTAVOS inteiros (`valor_centavos`). Número com vírgula (float)
    erra contas pequenas (0,1 + 0,2); inteiro não erra.
  - Lançamento NUNCA é apagado nem editado: se foi errado, é CANCELADO (fica o registro de
    quem cancelou, quando e por quê). É a mesma ideia de "esconder em vez de apagar" do projeto,
    só que mais rígida, porque aqui é dinheiro.
  - `dia` é o dia no horário de Brasília, gravado na hora do lançamento. É por ele que a
    planilha separa as semanas.
  - `usuario_nome` guarda uma CÓPIA do nome de quem lançou. Se a pessoa mudar o nome depois,
    o registro antigo continua mostrando quem era na hora.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, false
from sqlalchemy.orm import validates

from app.core.caixa import ACEITAM_ZERO, VALOR_MAXIMO_CENTAVOS, Tipo
from app.core.datas import agora_utc, hoje_no_brasil
from app.core.exceptions import ValorInvalido
from app.db.database import Base

TAMANHO_MAXIMO_DESCRICAO = 200
TAMANHO_MAXIMO_MOTIVO = 200
TAMANHO_MINIMO_MOTIVO = 3


class MovimentoDeCaixa(Base):
    """Um lançamento do caixa."""

    __tablename__ = "cash_movements"

    id = Column(Integer, primary_key=True, index=True)
    tipo = Column(String(12), nullable=False, index=True)
    valor_centavos = Column(Integer, nullable=False)
    descricao = Column(String(TAMANHO_MAXIMO_DESCRICAO), nullable=False, default="")
    dia = Column(Date, nullable=False, default=hoje_no_brasil, index=True)
    criado_em = Column(DateTime(timezone=True), nullable=False, default=agora_utc)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    usuario_nome = Column(String(120), nullable=False)

    # Cancelamento (o lançamento continua no banco)
    cancelado = Column(Boolean, nullable=False, default=False, server_default=false(), index=True)
    cancelado_em = Column(DateTime(timezone=True), nullable=True)
    cancelado_por = Column(String(120), nullable=False, default="")
    motivo_cancelamento = Column(String(TAMANHO_MAXIMO_MOTIVO), nullable=False, default="")

    def __init__(
        self,
        *,
        tipo: str,
        valor_centavos: int,
        usuario_id: int,
        usuario_nome: str,
        descricao: str | None = "",
        dia: date | None = None,
    ) -> None:
        """Cria um lançamento. ORDEM IMPORTA: o tipo é atribuído antes do valor, porque a
        regra do valor depende do tipo (entrada de R$ 0 não pode; abertura de R$ 0 pode)."""
        self.tipo = tipo
        self.valor_centavos = valor_centavos
        self.descricao = descricao
        self.usuario_id = usuario_id
        self.usuario_nome = usuario_nome
        self.dia = dia or hoje_no_brasil()
        self.criado_em = agora_utc()  # definido aqui (e não só no default) para a ordem ficar certa mesmo antes de salvar
        self.cancelado = False

    # ------------------------------ comportamentos ------------------------------
    def cancelar(self, motivo: str, por: str) -> None:
        """Marca como cancelado. As regras de QUANDO pode cancelar ficam em core/caixa.py.

        Raises:
            ValorInvalido: se o motivo for curto demais ou longo demais.
        """
        texto = (motivo or "").strip()
        if len(texto) < TAMANHO_MINIMO_MOTIVO:
            raise ValorInvalido(f"Explique o motivo do cancelamento (mínimo {TAMANHO_MINIMO_MOTIVO} letras).")
        if len(texto) > TAMANHO_MAXIMO_MOTIVO:
            raise ValorInvalido(f"O motivo pode ter no máximo {TAMANHO_MAXIMO_MOTIVO} caracteres.")
        self.cancelado = True
        self.cancelado_em = agora_utc()
        self.cancelado_por = por
        self.motivo_cancelamento = texto

    # ------------------------------ validações ------------------------------
    @validates("tipo")
    def _validar_tipo(self, _campo: str, valor: str) -> str:
        try:
            return Tipo(valor).value
        except ValueError:
            aceitos = ", ".join(t.value for t in Tipo)
            raise ValorInvalido(f"Tipo de lançamento inválido. Valores aceitos: {aceitos}.") from None

    @validates("valor_centavos")
    def _validar_valor(self, _campo: str, valor: int) -> int:
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise ValorInvalido("O valor precisa ser um número.")
        if valor < 0:
            raise ValorInvalido("O valor não pode ser negativo.")
        if valor == 0 and Tipo(self.tipo) not in ACEITAM_ZERO:
            raise ValorInvalido("O valor precisa ser maior que zero.")
        if valor > VALOR_MAXIMO_CENTAVOS:
            raise ValorInvalido("O valor está acima do máximo permitido.")
        return valor

    @validates("descricao")
    def _validar_descricao(self, _campo: str, valor: str | None) -> str:
        texto = (valor or "").strip()
        if len(texto) > TAMANHO_MAXIMO_DESCRICAO:
            raise ValorInvalido(f"A descrição pode ter no máximo {TAMANHO_MAXIMO_DESCRICAO} caracteres.")
        return texto

    def __repr__(self) -> str:
        return f"<MovimentoDeCaixa id={self.id} {self.tipo} {self.valor_centavos}c dia={self.dia} cancelado={self.cancelado}>"

"""Entidade Mensagem: um contato enviado pelo formulário do site."""

from __future__ import annotations

import re
from datetime import datetime
from string import digits

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text, false
from sqlalchemy.orm import validates

from app.core.datas import agora_utc
from app.core.exceptions import ValorInvalido
from app.core.servicos import Servico
from app.db.database import Base

TAMANHO_MINIMO_NOME = 2
TAMANHO_MAXIMO_NOME = 120
TAMANHO_MINIMO_TEXTO = 5
TAMANHO_MAXIMO_TEXTO = 2000
TAMANHO_MAXIMO_EMAIL = 180  # o mesmo limite do e-mail do Usuario

# Formato mínimo de e-mail: algo@algo.algo, sem espaços. (A prova de verdade é o
# e-mail chegar; isto só barra erro de digitação óbvio.)
PADRAO_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Mensagem(Base):
    """Mensagem de contato recebida pelo site."""

    __tablename__ = "mensagens"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(TAMANHO_MAXIMO_NOME), nullable=False)
    # Só dígitos, com DDD e sem o 55: 10 (fixo) ou 11 (celular) caracteres.
    telefone = Column(String(11), nullable=False)
    texto = Column(Text, nullable=False)
    # Começa como não lida; o admin marca como lida no painel.
    lida = Column(Boolean, nullable=False, default=False, server_default=false(), index=True)
    criado_em = Column(DateTime(timezone=True), nullable=False, default=agora_utc, index=True)

    # --- Lembretes por e-mail (Dia 6). Todos opcionais: o formulário antigo continua valendo. ---
    email = Column(String(TAMANHO_MAXIMO_EMAIL), nullable=True, index=True)
    # Código do serviço pedido (ver app/core/servicos.py), ex.: "troca_de_oleo".
    servico = Column(String(30), nullable=True)
    # O cliente marcou "Quero receber lembretes"? Sem isso, nenhum e-mail é enviado.
    aceita_lembretes = Column(Boolean, nullable=False, default=False, server_default=false())
    # Quando o lembrete deste pedido foi enviado (None = ainda não). Evita repetir o e-mail.
    lembrete_enviado_em = Column(DateTime(timezone=True), nullable=True)

    def __init__(
        self,
        *,
        nome: str,
        telefone: str,
        texto: str,
        email: str | None = None,
        servico: Servico | str | None = None,
        aceita_lembretes: bool = False,
    ) -> None:
        """Cria uma mensagem nova (não lida). Os validadores abaixo rodam em cada atribuição."""
        self.nome = nome
        self.telefone = telefone
        self.texto = texto
        self.email = email
        self.servico = servico
        self.aceita_lembretes = bool(aceita_lembretes)
        # Regra que envolve dois campos: não dá para guardar num @validates de um só.
        if self.aceita_lembretes and not self.email:
            raise ValorInvalido("Para receber lembretes, informe seu e-mail.")
        if self.aceita_lembretes and not self.servico:
            raise ValorInvalido("Para receber lembretes, escolha o serviço.")

    @staticmethod
    def normalizar_telefone(telefone: str) -> str:
        """Deixa só os dígitos e tira o "55" do país, se houver.

        "(35) 99804-8483" -> "35998048483"      "+55 35 99804-8483" -> "35998048483"

        O 55 só é tirado quando o tamanho confirma que ele é o país (12 ou 13 dígitos):
        55 também é um DDD (Santa Maria/RS), e "55 99999-9999" tem 11 dígitos.
        """
        so_digitos = "".join(c for c in telefone if c in digits)
        if so_digitos.startswith("55") and len(so_digitos) in (12, 13):
            so_digitos = so_digitos[2:]
        return so_digitos

    def marcar_como_lida(self) -> None:
        """Marca a mensagem como lida."""
        self.lida = True

    def registrar_lembrete_enviado(self, quando: datetime) -> None:
        """Anota que o lembrete deste pedido já foi enviado (para não repetir)."""
        self.lembrete_enviado_em = quando

    @validates("nome")
    def _validar_nome(self, _campo: str, valor: str) -> str:
        nome = (valor or "").strip()
        if not TAMANHO_MINIMO_NOME <= len(nome) <= TAMANHO_MAXIMO_NOME:
            raise ValorInvalido(f"Informe seu nome (mínimo {TAMANHO_MINIMO_NOME} letras).")
        return nome

    @validates("telefone")
    def _validar_telefone(self, _campo: str, valor: str) -> str:
        numero = self.normalizar_telefone(valor or "")
        if len(numero) not in (10, 11):
            raise ValorInvalido("Informe um telefone com DDD.")
        return numero

    @validates("texto")
    def _validar_texto(self, _campo: str, valor: str) -> str:
        texto = (valor or "").strip()
        if len(texto) < TAMANHO_MINIMO_TEXTO:
            raise ValorInvalido(f"Escreva sua mensagem (mínimo {TAMANHO_MINIMO_TEXTO} caracteres).")
        if len(texto) > TAMANHO_MAXIMO_TEXTO:
            raise ValorInvalido(f"A mensagem pode ter no máximo {TAMANHO_MAXIMO_TEXTO} caracteres.")
        return texto

    @validates("email")
    def _validar_email(self, _campo: str, valor: str | None) -> str | None:
        email = (valor or "").strip().lower()
        if not email:
            return None  # e-mail é opcional
        if len(email) > TAMANHO_MAXIMO_EMAIL or not PADRAO_EMAIL.match(email):
            raise ValorInvalido("Informe um e-mail válido.")
        return email

    @validates("servico")
    def _validar_servico(self, _campo: str, valor: Servico | str | None) -> str | None:
        if valor is None or valor == "":
            return None
        try:
            return Servico(valor).value  # aceita o Enum ou o texto do banco
        except ValueError:
            raise ValorInvalido("Escolha um serviço da lista.") from None

    def __repr__(self) -> str:
        return f"<Mensagem id={self.id} nome={self.nome!r} lida={self.lida}>"

"""Fotos dos produtos: validar, guardar no disco, apagar e montar a URL.

Este arquivo não conhece HTTP nem banco: recebe bytes e devolve texto. Por isso dá
para testá-lo sozinho, sem subir a API.

O QUE O BANCO GUARDA: só o caminho RELATIVO, ex.: "/uploads/products/abc123.jpg".
A URL completa ("http://localhost:8000/uploads/products/abc123.jpg") é montada só
na hora de responder. Resultado: se o domínio da API mudar, nenhum dado precisa mudar.
"""

from __future__ import annotations

import uuid
from pathlib import Path

from app.core.exceptions import ImagemInvalida

# Tipos que o admin pode enviar -> extensão com que o arquivo é salvo.
EXTENSOES_POR_TIPO = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}

# Limite do tamanho da foto: 2 MB.
TAMANHO_MAXIMO_BYTES = 2 * 1024 * 1024

# A subpasta (dentro de UPLOADS_DIR) e o começo do caminho que o banco guarda.
SUBPASTA_PRODUTOS = "products"
SUBPASTA_NOVIDADES = "news"  # Dia 10: as fotos das novidades ficam em uploads/news/


def extensao_pela_assinatura(dados: bytes) -> str | None:
    """Descobre o tipo REAL do arquivo olhando os primeiros bytes (a "assinatura").

    Por que não confiar no tipo que o navegador informa? Porque ele vem de quem
    envia e pode ser falso: um PDF (ou um programa) renomeado para .jpg diria
    "image/jpeg". Os primeiros bytes de um arquivo de verdade não mentem.

    Devolve ".jpg", ".png" ou ".webp"; ou None se não for nenhuma das três.
    """
    if dados[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if dados[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if dados[:4] == b"RIFF" and dados[8:12] == b"WEBP":
        return ".webp"
    return None


class ArmazenamentoDeImagens:
    """Guarda fotos (de produtos ou de novidades) em uma subpasta do disco.

    A subpasta é um parâmetro (Dia 10): a MESMA classe, com as MESMAS conferências,
    serve produtos (uploads/products/) e novidades (uploads/news/). Sem informar,
    continua sendo "products", então o código dos Dias 7 a 9 não muda.
    """

    def __init__(
        self, pasta_de_uploads: Path, url_da_api: str, subpasta: str = SUBPASTA_PRODUTOS
    ) -> None:
        # Ex.: pasta_de_uploads = Path("uploads"); as fotos ficam em uploads/<subpasta>/
        self._pasta = Path(pasta_de_uploads) / subpasta
        # Começo do caminho que o banco guarda, ex.: "/uploads/news/"
        self._prefixo = f"/uploads/{subpasta}/"
        self._url_da_api = url_da_api.rstrip("/")

    def salvar(self, tipo_informado: str | None, dados: bytes) -> str:
        """Valida a foto, grava no disco e devolve o caminho relativo para o banco.

        As três conferências, nesta ordem (da mais barata para a mais cara):
          1. o tipo informado é JPG, PNG ou WebP?
          2. cabe em 2 MB?
          3. os primeiros bytes confirmam que é mesmo uma imagem?

        Raises:
            ImagemInvalida: se qualquer conferência falhar (a API responde 400).
        """
        if tipo_informado not in EXTENSOES_POR_TIPO:
            raise ImagemInvalida("Envie uma imagem JPG, PNG ou WebP.")
        if len(dados) > TAMANHO_MAXIMO_BYTES:
            raise ImagemInvalida("A imagem passa de 2 MB.")
        # A extensão vem do conteúdo, não do tipo informado: o que vale é o que o arquivo É.
        extensao = extensao_pela_assinatura(dados)
        if extensao is None:
            raise ImagemInvalida("O arquivo não é uma imagem válida.")

        self._pasta.mkdir(parents=True, exist_ok=True)
        # Nome sorteado: NUNCA se usa o nome que veio do navegador (poderia conter
        # "../" para escrever fora da pasta, ou repetir o nome de outra foto).
        nome = f"{uuid.uuid4().hex}{extensao}"
        (self._pasta / nome).write_bytes(dados)
        return f"{self._prefixo}{nome}"

    def apagar(self, caminho: str) -> None:
        """Apaga a foto do disco, se ela for uma das nossas. Não falha se não existir.

        Só mexe em caminhos que começam com o prefixo desta subpasta (ex.: "/uploads/products/"): assim uma imagem
        externa (link http...) ou um valor estranho nunca apaga arquivo nenhum.
        """
        if not caminho.startswith(self._prefixo):
            return
        # Path(...).name fica só com o nome do arquivo: derruba qualquer "../" no meio.
        (self._pasta / Path(caminho).name).unlink(missing_ok=True)

    def url(self, caminho: str) -> str:
        """Transforma o caminho guardado no banco na URL completa que o <img> do site usa."""
        if not caminho:
            return ""  # produto sem foto: o ProductCard do front mostra um quadro com ícone
        if caminho.startswith(("http://", "https://")):
            return caminho  # já é uma URL completa (foto hospedada em outro lugar)
        return f"{self._url_da_api}{caminho}"

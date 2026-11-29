"""Envia os lembretes por e-mail que venceram. Feito para rodar UMA VEZ POR DIA.

Uso, na raiz do projeto, com o venv ativo:

    python -m scripts.enviar_lembretes

Rodar duas vezes no mesmo dia é seguro: cada lembrete é marcado como enviado e
não se repete. Se algum e-mail falhar, o script termina com código 1 (o Render
mostra a execução como falha) e o lembrete é tentado de novo na próxima vez.

Sem SMTP_HOST no .env, os e-mails só aparecem no terminal (nada é enviado).
"""

from __future__ import annotations

import sys

from app.core.cancelamento import TokenDeCancelamento
from app.core.config import obter_configuracao
from app.core.envio_email import criar_enviador
from app.db.database import SessionLocal, criar_tabelas
from app.repositories import MensagemRepositorio
from app.services import LembreteServico


def main() -> int:
    """Monta o serviço, envia os lembretes vencidos e conta o resultado."""
    config = obter_configuracao()
    config.validar()  # falha cedo e com mensagem clara se o .env estiver incompleto
    criar_tabelas()

    with SessionLocal() as sessao:
        servico = LembreteServico(
            MensagemRepositorio(sessao),
            criar_enviador(config),
            TokenDeCancelamento(config.chave_secreta),
            config.url_do_site,
        )
        resultado = servico.enviar_vencidos()

    print(f"Lembretes enviados: {resultado.enviados} | com falha: {resultado.falhas}")
    return 1 if resultado.falhas else 0


if __name__ == "__main__":
    sys.exit(main())

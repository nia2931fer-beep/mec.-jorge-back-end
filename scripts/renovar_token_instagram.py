"""Renova o token do Instagram por mais 60 dias.

Como usar (no seu computador, na pasta do projeto):

    python -m scripts.renovar_token_instagram

Ele lê INSTAGRAM_TOKEN do .env, pede um token novo ao Instagram e IMPRIME o novo.
Depois é só colar o token novo no .env e, no Render, em Environment > INSTAGRAM_TOKEN
(e clicar em Save: a API reinicia sozinha).

Quando renovar? A cada ~45 dias (ponha um lembrete no celular). O token precisa ter
pelo menos 24 horas de vida e NÃO pode ter vencido; se venceu, gere outro no painel da Meta.
"""

from __future__ import annotations

import sys

from app.core.config import obter_configuracao
from app.core.exceptions import InstagramIndisponivel
from app.core.instagram import renovar_token


def main() -> int:
    token = obter_configuracao().instagram_token
    if not token:
        print("INSTAGRAM_TOKEN está vazio no .env. Cole o token atual e rode de novo.")
        return 1
    try:
        novo, segundos = renovar_token(token)
    except InstagramIndisponivel as erro:
        print(f"Não deu certo: {erro}")
        return 1
    print(f"Token renovado! Vale por mais {segundos // 86400} dias.\n")
    print("Cole no .env e no Render (Environment):\n")
    print(f"INSTAGRAM_TOKEN={novo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

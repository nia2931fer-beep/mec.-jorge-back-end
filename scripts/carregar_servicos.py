"""Carga inicial dos serviços: cadastra os 6 que já existiam no site.

Uso, na raiz do projeto, com o venv ativo:

    python -m scripts.carregar_servicos

É SEGURO REPETIR: se a tabela já tiver serviços, não faz nada.

ATENÇÃO: os textos de "details" (como o serviço é feito) abaixo são PROVISÓRIOS,
escritos só para a tela "Saiba mais" não ficar vazia. O texto real deve vir do
Jorge/Liliam: edite pelo painel do administrador (/admin/servicos).
"""

from __future__ import annotations

import sys

from sqlalchemy.orm import Session

from app.db.database import SessionLocal, criar_tabelas
from app.models import ServicoDaOficina
from app.repositories import ServicoDaOficinaRepositorio

SERVICOS_INICIAIS = [
    {"title": "Manutenção", "description": "Revisões e manutenção preventiva.", "icon": "wrench",
     "details": "Revisão geral do veículo: conferimos fluidos, correias, freios, suspensão e itens de segurança "
                "para evitar problemas antes que aconteçam. (Texto provisório: edite pelo painel.)"},
    {"title": "Troca de óleo", "description": "Óleo e filtros.", "icon": "droplets",
     "details": "Trocamos o óleo do motor e o filtro, conferindo o nível e o tipo de óleo indicado para o seu "
                "carro. (Texto provisório: edite pelo painel.)"},
    {"title": "Freios", "description": "Verificação e manutenção.", "icon": "circle-dot",
     "details": "Verificamos pastilhas, discos e fluido de freio e fazemos a troca quando necessário. "
                "(Texto provisório: edite pelo painel.)"},
    {"title": "Diagnóstico", "description": "Identificação de problemas.", "icon": "scan-search",
     "details": "Usamos scanner e testes para identificar a causa do problema antes de trocar qualquer peça. "
                "(Texto provisório: edite pelo painel.)"},
    {"title": "Elétrica", "description": "Sistema elétrico automotivo.", "icon": "zap",
     "details": "Bateria, alternador, motor de arranque, lâmpadas e fiação: testamos e consertamos o sistema "
                "elétrico. (Texto provisório: edite pelo painel.)"},
    {"title": "Suspensão", "description": "Amortecedores e componentes.", "icon": "arrow-down-up",
     "details": "Inspecionamos amortecedores, molas, buchas e pivôs, e trocamos o que estiver gasto. "
                "(Texto provisório: edite pelo painel.)"},
]


def carregar(sessao: Session) -> int:
    """Cadastra os serviços iniciais se a tabela estiver vazia. Devolve quantos criou (0 = já havia)."""
    repositorio = ServicoDaOficinaRepositorio(sessao)
    if repositorio.contar() > 0:
        return 0
    for dados in SERVICOS_INICIAIS:
        repositorio.salvar(ServicoDaOficina(**dados))
    return len(SERVICOS_INICIAIS)


def main() -> int:
    criar_tabelas()
    with SessionLocal() as sessao:
        criados = carregar(sessao)
    print(f"{criados} serviços criados." if criados else "A tabela já tem serviços; nada a fazer.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

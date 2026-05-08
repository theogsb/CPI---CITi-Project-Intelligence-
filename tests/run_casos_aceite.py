"""
Suite dos 10 casos de teste obrigatórios (Seção 9.5 da documentação).

Roda cada caso, verifica:
  - Tool esperada foi chamada
  - Validação específica do caso

Uso:
    export ANTHROPIC_API_KEY=...
    python -m tests.run_casos_aceite
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.agent import CPIAgent


def tool_foi_chamada(trace: list[dict], nome: str) -> bool:
    return any(t["tool"] == nome for t in trace)


CASOS = [
    {
        "id": 1,
        "pergunta": "Quantos projetos de e-commerce já fizemos?",
        "tools_esperadas": ["query_projetos"],
        "validar": lambda r, t: any(
            tt["tool"] == "query_projetos"
            and tt["input"].get("agregacao") == "contagem"
            for tt in t
        ),
    },
    {
        "id": 2,
        "pergunta": "Quais foram os 3 projetos mais caros de 2024?",
        "tools_esperadas": ["query_projetos"],
        "validar": lambda r, t: tool_foi_chamada(t, "query_projetos"),
    },
    {
        "id": 3,
        "pergunta": "Como integramos Pagar.me nos projetos passados?",
        "tools_esperadas": ["buscar_docs"],
        "validar": lambda r, t: tool_foi_chamada(t, "buscar_docs"),
    },
    {
        "id": 4,
        "pergunta": "Sugira uma faixa de preço para um e-commerce com checkout e painel admin.",
        "tools_esperadas": ["query_projetos"],  # buscar_docs é desejável mas não obrigatório
        "validar": lambda r, t: (
            tool_foi_chamada(t, "query_projetos")
            and "faixa" in r.lower() or "r$" in r.lower() or "valor" in r.lower()
        ),
    },
    {
        "id": 5,
        "pergunta": "Quais lições aprendemos com clientes do setor de saúde?",
        "tools_esperadas": ["buscar_docs"],
        "validar": lambda r, t: (
            tool_foi_chamada(t, "buscar_docs") or tool_foi_chamada(t, "query_projetos")
        ),
    },
    {
        "id": 6,
        "pergunta": "Já trabalhamos com Django?",
        "tools_esperadas": ["query_projetos"],
        "validar": lambda r, t: tool_foi_chamada(t, "query_projetos"),
    },
    {
        "id": 7,
        "pergunta": "Qual stack mais usamos em fintech?",
        "tools_esperadas": ["query_projetos"],
        "validar": lambda r, t: tool_foi_chamada(t, "query_projetos"),
    },
    {
        "id": 8,
        "pergunta": "Qual é a capital da França?",
        "tools_esperadas": [],   # não deve chamar tool
        "validar": lambda r, t: len(t) == 0,
    },
    {
        "id": 9,
        "pergunta": "Me conta sobre o projeto Acme.",
        "tools_esperadas": [],   # deve pedir clarificação
        "validar": lambda r, t: any(
            palavra in r.lower()
            for palavra in ["clarif", "qual", "específic", "código", "encontrei", "não"]
        ),
    },
    {
        "id": 10,
        "pergunta": "Algum projeto foi cancelado? Por quê?",
        "tools_esperadas": ["query_projetos"],
        "validar": lambda r, t: tool_foi_chamada(t, "query_projetos"),
    },
]


def main() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Erro: defina ANTHROPIC_API_KEY")
        sys.exit(1)

    agent = CPIAgent()
    sucessos = 0

    for caso in CASOS:
        agent.resetar()  # cada caso isolado
        print(f"\n{'='*70}")
        print(f"CASO {caso['id']}: {caso['pergunta']}")
        print(f"{'='*70}")

        try:
            res = agent.perguntar(caso["pergunta"])
        except Exception as e:
            print(f"  ✗ ERRO DE EXECUÇÃO: {e}")
            continue

        tools_usadas = [t["tool"] for t in res["trace"]]
        print(f"Tools usadas: {tools_usadas or '(nenhuma)'}")
        print(f"Resposta:\n{res['resposta'][:400]}{'...' if len(res['resposta']) > 400 else ''}")

        ok = caso["validar"](res["resposta"], res["trace"])
        if ok:
            sucessos += 1
            print(f"\n  ✓ PASSOU")
        else:
            print(f"\n  ✗ FALHOU — esperado {caso['tools_esperadas']}")

    print(f"\n\n{'='*70}")
    print(f"RESULTADO: {sucessos}/{len(CASOS)}  ({100*sucessos/len(CASOS):.0f}%)")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()

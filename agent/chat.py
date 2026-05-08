"""
CLI de chat com o CPI.

Uso:
    export ANTHROPIC_API_KEY=...
    python -m agent.chat

Comandos especiais:
    /reset    limpa histórico
    /trace    mostra o trace da última pergunta
    /sair     encerra
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # valida .env e levanta EnvironmentError se faltar chave
from agent.agent import CPIAgent


def colorir(texto: str, cor: str) -> str:
    cores = {
        "azul": "\033[94m", "verde": "\033[92m", "amarelo": "\033[93m",
        "cinza": "\033[90m", "negrito": "\033[1m", "reset": "\033[0m",
    }
    return f"{cores.get(cor, '')}{texto}{cores['reset']}"


def main() -> None:
    provedor = config.PROVIDER.upper()
    modelo = config.MODEL

    print(colorir("\n╭─────────────────────────────────────────╮", "azul"))
    print(colorir("│  CPI — CITi Project Intelligence        │", "azul"))
    print(colorir("│  Memória institucional dos projetos     │", "azul"))
    print(colorir("╰─────────────────────────────────────────╯", "azul"))
    print(colorir(f"  Provedor : {provedor}  ({modelo})", "cinza"))
    print(colorir("  Comandos : /reset  /trace  /sair\n", "cinza"))

    agent = CPIAgent()
    ultimo_resultado = None

    while True:
        try:
            pergunta = input(colorir("você > ", "negrito")).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not pergunta:
            continue

        if pergunta == "/sair":
            break
        if pergunta == "/reset":
            agent.resetar()
            ultimo_resultado = None
            print(colorir("(histórico limpo)\n", "cinza"))
            continue
        if pergunta == "/trace":
            if not ultimo_resultado:
                print(colorir("(nenhuma pergunta feita ainda)\n", "cinza"))
                continue
            print(colorir("\n--- TRACE ---", "amarelo"))
            for i, t in enumerate(ultimo_resultado["trace"], 1):
                print(colorir(f"[{i}] {t['tool']}", "amarelo"))
                print(colorir(f"    input:  {t['input']}", "cinza"))
                print(colorir(f"    output: {t['output_summary']}", "cinza"))
            print(colorir(f"iterações: {ultimo_resultado['iteracoes']}\n", "amarelo"))
            continue

        try:
            ultimo_resultado = agent.perguntar(pergunta)
        except Exception as e:
            print(colorir(f"\n[erro] {e}\n", "amarelo"))
            continue

        print()
        print(colorir("CPI > ", "verde") + ultimo_resultado["resposta"])
        if ultimo_resultado["trace"]:
            tools_usadas = ", ".join(t["tool"] for t in ultimo_resultado["trace"])
            print(colorir(f"      ↳ tools: {tools_usadas}", "cinza"))
        print()


if __name__ == "__main__":
    main()

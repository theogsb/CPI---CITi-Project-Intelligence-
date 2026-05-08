"""
Smoke test sem chamada à API. Valida:
- Imports OK
- Tools rodam isoladamente
- Definições de tools são válidas (json-serializáveis)
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.tool_query_projetos import query_projetos, TOOL_DEFINITION as TQ
from agent.tool_buscar_docs import buscar_docs, TOOL_DEFINITION as TB


def main():
    print("→ Validando definições de tools (serializáveis em JSON)")
    json.dumps(TQ, ensure_ascii=False)
    json.dumps(TB, ensure_ascii=False)
    print("  ✓ OK")

    print("\n→ query_projetos: contagem por setor")
    setores = ["e-commerce", "edtech", "saude", "fintech", "institucional", "b2b-saas", "outros"]
    total = 0
    for s in setores:
        r = query_projetos(filtros={"setor": s}, agregacao="contagem")
        n = r["resultado"]
        total += n
        print(f"  {s:18s} = {n}")
    print(f"  TOTAL              = {total}")

    print("\n→ query_projetos: top 3 mais caros geral")
    r = query_projetos(ordenar_por="valor_total", limite=3)
    for p in r["projetos"]:
        print(f"  {p['codigo']}  R$ {p['valor_total_brl']:>9,.2f}  {p['nome']}")

    print("\n→ query_projetos: cancelados")
    r = query_projetos(filtros={"status": "cancelado"})
    for p in r["projetos"]:
        print(f"  {p['codigo']}  {p['nome']}")

    print("\n→ buscar_docs: 'cobrança recorrente Stripe'")
    r = buscar_docs("cobrança recorrente Stripe assinatura", top_k=3)
    for t in r["trechos"]:
        print(f"  [{t['score']:.3f}] {t['codigo']}  {t['tipo_doc']}")

    print("\n→ buscar_docs com filtro de setor")
    r = buscar_docs("integração HL7 sistema hospitalar", setor="saude", top_k=2)
    for t in r["trechos"]:
        print(f"  [{t['score']:.3f}] {t['codigo']}  {t['tipo_doc']}")

    print("\n✓ Tudo funcionando.")


if __name__ == "__main__":
    main()

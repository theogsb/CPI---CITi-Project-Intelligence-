"""
Tool: query_projetos
====================

Consulta dados estruturados de projetos. Usada pelo LLM para perguntas com
filtros, rankings, agregações ou comparações numéricas.

A interface é declarativa (dict de filtros) — o LLM nunca escreve SQL diretamente.
Isso evita injeção e mantém a superfície de ataque mínima.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import config

DB_PATH = config.DB_PATH

# Colunas permitidas em ordenação (whitelist contra SQL injection)
ORDENAR_PERMITIDO = {
    "valor_total":  "p.valor_total_brl",
    "valor_corrigido": "p.valor_corrigido_brl",
    "margem":       "p.margem_percentual",
    "data_inicio":  "p.data_inicio",
    "horas_reais":  "p.horas_reais",
}


def _conectar() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def query_projetos(
    filtros: dict[str, Any] | None = None,
    ordenar_por: str | None = None,
    limite: int = 5,
    agregacao: str = "nenhuma",
) -> dict[str, Any]:
    """
    Executa consulta estruturada na base canônica.

    filtros suportados:
        setor:         str — um dos setores válidos
        status:        str — concluido, cancelado, em_andamento, pausado
        tecnologia:    str — nome de uma tecnologia (filtra projetos que a usam)
        ano_min:       int — ano de início >= ano_min
        ano_max:       int — ano de início <= ano_max
        valor_min_brl: float
        valor_max_brl: float
        cliente_contem: str — busca parcial no nome do cliente

    ordenar_por: chave de ORDENAR_PERMITIDO, sempre DESC
    limite: int (1..50)
    agregacao: nenhuma | media | soma | contagem
    """
    filtros = filtros or {}
    limite = max(1, min(int(limite or 5), 50))

    where = ["1=1"]
    params: list[Any] = []

    if "setor" in filtros and filtros["setor"]:
        where.append("p.setor = ?")
        params.append(filtros["setor"])

    if "status" in filtros and filtros["status"]:
        where.append("p.status = ?")
        params.append(filtros["status"])

    if "tecnologia" in filtros and filtros["tecnologia"]:
        where.append("""
            p.id IN (
                SELECT pt.projeto_id
                FROM projeto_tecnologias pt
                JOIN tecnologias t ON t.id = pt.tecnologia_id
                WHERE LOWER(t.nome) = LOWER(?)
            )
        """)
        params.append(filtros["tecnologia"])

    if "ano_min" in filtros and filtros["ano_min"]:
        where.append("CAST(SUBSTR(p.data_inicio, 1, 4) AS INTEGER) >= ?")
        params.append(int(filtros["ano_min"]))

    if "ano_max" in filtros and filtros["ano_max"]:
        where.append("CAST(SUBSTR(p.data_inicio, 1, 4) AS INTEGER) <= ?")
        params.append(int(filtros["ano_max"]))

    if "valor_min_brl" in filtros and filtros["valor_min_brl"] is not None:
        where.append("p.valor_total_brl >= ?")
        params.append(float(filtros["valor_min_brl"]))

    if "valor_max_brl" in filtros and filtros["valor_max_brl"] is not None:
        where.append("p.valor_total_brl <= ?")
        params.append(float(filtros["valor_max_brl"]))

    if "cliente_contem" in filtros and filtros["cliente_contem"]:
        where.append("LOWER(p.cliente) LIKE LOWER(?)")
        params.append(f"%{filtros['cliente_contem']}%")

    where_sql = " AND ".join(where)

    conn = _conectar()
    cur = conn.cursor()

    # --------- Modo agregação ---------
    if agregacao and agregacao != "nenhuma":
        if agregacao == "contagem":
            sql = f"SELECT COUNT(*) AS resultado FROM projetos p WHERE {where_sql}"
            cur.execute(sql, params)
            n = cur.fetchone()["resultado"]
            conn.close()
            return {
                "modo": "agregacao",
                "agregacao": "contagem",
                "filtros_aplicados": filtros,
                "resultado": n,
            }
        elif agregacao in ("media", "soma"):
            fn = "AVG" if agregacao == "media" else "SUM"
            sql = f"""
                SELECT
                    {fn}(p.valor_total_brl) AS valor,
                    {fn}(p.horas_reais)     AS horas,
                    {fn}(p.margem_percentual) AS margem,
                    COUNT(*)                AS amostra
                FROM projetos p WHERE {where_sql}
            """
            cur.execute(sql, params)
            row = cur.fetchone()
            conn.close()
            return {
                "modo": "agregacao",
                "agregacao": agregacao,
                "filtros_aplicados": filtros,
                "resultado": {
                    "valor_total_brl": row["valor"],
                    "horas_reais": row["horas"],
                    "margem_percentual": row["margem"],
                    "amostra": row["amostra"],
                },
            }

    # --------- Modo lista ---------
    order_sql = ""
    if ordenar_por and ordenar_por in ORDENAR_PERMITIDO:
        col = ORDENAR_PERMITIDO[ordenar_por]
        # SQLite trata NULL como menor; pra DESC isso põe NULL no fim, que é o desejado
        order_sql = f"ORDER BY {col} DESC"
    else:
        order_sql = "ORDER BY p.data_inicio DESC"

    sql = f"""
        SELECT
            p.id, p.codigo, p.nome, p.cliente, p.setor, p.status,
            p.data_inicio, p.data_fim, p.tipo_contrato,
            p.valor_total_brl, p.valor_corrigido_brl,
            p.horas_estimadas, p.horas_reais, p.margem_percentual,
            p.resumo_escopo
        FROM projetos p
        WHERE {where_sql}
        {order_sql}
        LIMIT ?
    """
    cur.execute(sql, params + [limite])
    rows = [dict(r) for r in cur.fetchall()]

    # enriquecer cada projeto com tecnologias e qtd de lições
    for r in rows:
        cur.execute("""
            SELECT t.nome FROM tecnologias t
            JOIN projeto_tecnologias pt ON pt.tecnologia_id = t.id
            WHERE pt.projeto_id = ?
            ORDER BY t.nome
        """, (r["id"],))
        r["tecnologias"] = [x["nome"] for x in cur.fetchall()]

        cur.execute(
            "SELECT COUNT(*) AS n FROM licoes_aprendidas WHERE projeto_id = ?",
            (r["id"],),
        )
        r["qtd_licoes"] = cur.fetchone()["n"]

    conn.close()

    return {
        "modo": "lista",
        "filtros_aplicados": filtros,
        "ordenacao": ordenar_por,
        "total_retornado": len(rows),
        "projetos": rows,
    }


# Definição da tool para o LLM (formato Anthropic tool use)
TOOL_DEFINITION = {
    "name": "query_projetos",
    "description": (
        "Consulta dados estruturados de projetos do CITi. "
        "Use para perguntas com filtros, rankings, agregações ou comparações numéricas "
        "(preço, horas, margem, datas, contagens, comparativos por setor/tecnologia). "
        "NÃO use para perguntas descritivas sobre conteúdo de propostas ou lições aprendidas em texto livre — "
        "para isso, use buscar_docs."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "filtros": {
                "type": "object",
                "description": "Filtros aplicados na busca. Todos opcionais.",
                "properties": {
                    "setor": {
                        "type": "string",
                        "enum": ["e-commerce", "edtech", "saude", "fintech",
                                 "institucional", "b2b-saas", "outros"],
                    },
                    "status": {
                        "type": "string",
                        "enum": ["concluido", "cancelado", "em_andamento", "pausado"],
                    },
                    "tecnologia": {
                        "type": "string",
                        "description": "Nome exato da tecnologia (ex: 'Next.js', 'Django')",
                    },
                    "ano_min":       {"type": "integer"},
                    "ano_max":       {"type": "integer"},
                    "valor_min_brl": {"type": "number"},
                    "valor_max_brl": {"type": "number"},
                    "cliente_contem": {"type": "string"},
                },
            },
            "ordenar_por": {
                "type": "string",
                "enum": ["valor_total", "valor_corrigido", "margem",
                         "data_inicio", "horas_reais"],
                "description": "Ordenação descendente",
            },
            "limite": {
                "type": "integer",
                "description": "Quantos projetos retornar (default 5, max 50)",
                "default": 5,
            },
            "agregacao": {
                "type": "string",
                "enum": ["nenhuma", "media", "soma", "contagem"],
                "default": "nenhuma",
                "description": (
                    "'contagem' retorna número de projetos que batem com filtros. "
                    "'media'/'soma' agregam valor, horas e margem."
                ),
            },
        },
        "required": [],
    },
}

"""
Tool: buscar_membros
====================

Responde perguntas sobre membros do CITi e sua experiência:
  - Quem já trabalhou com tecnologia X?
  - Quem tem experiência em projetos de saúde?
  - Quais projetos determinado membro participou?
  - Quem é o membro mais experiente em fintech?
"""

from __future__ import annotations

import sqlite3
from typing import Any

import config

DB_PATH = config.DB_PATH


def _conectar() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def buscar_membros(
    tecnologia: str | None = None,
    setor: str | None = None,
    papel: str | None = None,
    nome_contem: str | None = None,
    status: str | None = None,
    ordenar_por: str = "projetos",
    limite: int = 10,
) -> dict[str, Any]:
    """
    Busca membros por experiência técnica ou histórico.

    tecnologia:   nome de uma tecnologia (ex: "Next.js") — retorna quem já usou
    setor:        filtra por experiência em um setor específico
    papel:        filtra por papel (dev_front, dev_back, etc.)
    nome_contem:  busca parcial no nome do membro
    status:       'ativo' ou 'inativo' (default: todos)
    ordenar_por:  'projetos' (mais projetos primeiro) ou 'nome'
    limite:       quantos membros retornar
    """
    conn = _conectar()
    cur = conn.cursor()

    # Subquery base: membros com contagem de projetos totais
    # Filtros de tecnologia e setor são aplicados via JOIN na subquery
    joins = ["JOIN membros m ON m.id = pm.membro_id"]
    joins.append("JOIN projetos p ON p.id = pm.projeto_id")
    where = ["1=1"]
    params: list[Any] = []

    if tecnologia:
        joins.append("""
            JOIN projeto_tecnologias pt ON pt.projeto_id = p.id
            JOIN tecnologias t ON t.id = pt.tecnologia_id
        """)
        where.append("LOWER(t.nome) = LOWER(?)")
        params.append(tecnologia)

    if setor:
        where.append("p.setor = ?")
        params.append(setor)

    if papel:
        where.append("pm.papel = ?")
        params.append(papel)

    if nome_contem:
        where.append("LOWER(m.nome) LIKE LOWER(?)")
        params.append(f"%{nome_contem}%")

    if status:
        where.append("m.status = ?")
        params.append(status)

    order = "COUNT(DISTINCT p.id) DESC" if ordenar_por == "projetos" else "m.nome ASC"

    sql = f"""
        SELECT
            m.id,
            m.nome,
            m.papel_principal,
            m.status,
            COUNT(DISTINCT p.id) AS projetos_filtrados
        FROM projeto_membros pm
        {chr(10).join(joins)}
        WHERE {" AND ".join(where)}
        GROUP BY m.id
        ORDER BY {order}
        LIMIT ?
    """
    cur.execute(sql, params + [limite])
    membros_rows = [dict(r) for r in cur.fetchall()]

    # Para cada membro, enriquecer com:
    # - total de projetos (sem filtro)
    # - tecnologias já usadas
    # - setores de experiência
    # - lista dos projetos (com filtros aplicados)
    for m in membros_rows:
        # Total geral de projetos do membro
        row = cur.execute(
            "SELECT COUNT(*) AS n FROM projeto_membros WHERE membro_id = ?",
            (m["id"],)
        ).fetchone()
        m["total_projetos"] = row["n"]

        # Tecnologias já usadas (todos os projetos do membro, sem filtro)
        techs = cur.execute("""
            SELECT DISTINCT t.nome
            FROM projeto_membros pm2
            JOIN projeto_tecnologias pt ON pt.projeto_id = pm2.projeto_id
            JOIN tecnologias t ON t.id = pt.tecnologia_id
            WHERE pm2.membro_id = ?
            ORDER BY t.nome
        """, (m["id"],)).fetchall()
        m["tecnologias"] = [r["nome"] for r in techs]

        # Setores de experiência
        setores = cur.execute("""
            SELECT DISTINCT p2.setor, COUNT(*) as n
            FROM projeto_membros pm2
            JOIN projetos p2 ON p2.id = pm2.projeto_id
            WHERE pm2.membro_id = ?
            GROUP BY p2.setor
            ORDER BY n DESC
        """, (m["id"],)).fetchall()
        m["setores"] = [r["setor"] for r in setores]

        # Projetos que batem com os filtros (lista compacta)
        proj_rows = cur.execute(f"""
            SELECT DISTINCT p.codigo, p.nome, p.setor, p.status, pm.papel
            FROM projeto_membros pm
            {chr(10).join(joins)}
            WHERE {" AND ".join(where)} AND m.id = ?
            ORDER BY p.data_inicio DESC
        """, params + [m["id"]]).fetchall()
        m["projetos_match"] = [
            {
                "codigo": r["codigo"],
                "nome": r["nome"],
                "setor": r["setor"],
                "status": r["status"],
                "papel": r["papel"],
            }
            for r in proj_rows
        ]

    conn.close()

    filtros = {k: v for k, v in {
        "tecnologia": tecnologia,
        "setor": setor,
        "papel": papel,
        "nome_contem": nome_contem,
        "status": status,
    }.items() if v}

    return {
        "filtros_aplicados": filtros,
        "total_retornado": len(membros_rows),
        "membros": membros_rows,
    }


def perfil_membro(nome: str) -> dict[str, Any]:
    """
    Retorna o perfil completo de um membro: todos os projetos, todas as techs,
    papéis exercidos, setores de experiência.
    """
    conn = _conectar()
    cur = conn.cursor()

    row = cur.execute(
        "SELECT * FROM membros WHERE LOWER(nome) LIKE LOWER(?)",
        (f"%{nome}%",)
    ).fetchone()

    if not row:
        conn.close()
        return {"erro": f"Membro '{nome}' não encontrado na base."}

    m = dict(row)

    projetos = cur.execute("""
        SELECT
            p.codigo, p.nome, p.setor, p.status,
            p.data_inicio, p.data_fim,
            pm.papel,
            GROUP_CONCAT(t.nome, ', ') AS tecnologias
        FROM projeto_membros pm
        JOIN projetos p ON p.id = pm.projeto_id
        LEFT JOIN projeto_tecnologias pt ON pt.projeto_id = p.id
        LEFT JOIN tecnologias t ON t.id = pt.tecnologia_id
        WHERE pm.membro_id = ?
        GROUP BY p.id
        ORDER BY p.data_inicio DESC
    """, (m["id"],)).fetchall()

    m["projetos"] = [dict(r) for r in projetos]
    m["total_projetos"] = len(m["projetos"])
    m["setores"] = list(dict.fromkeys(p["setor"] for p in m["projetos"]))
    all_techs = set()
    for p in m["projetos"]:
        if p["tecnologias"]:
            all_techs.update(p["tecnologias"].split(", "))
    m["tecnologias"] = sorted(all_techs)

    conn.close()
    return m


# ─── Definições das tools para o LLM ─────────────────────────────────────────

TOOL_BUSCAR_MEMBROS = {
    "name": "buscar_membros",
    "description": (
        "Busca membros do CITi por experiência técnica ou histórico de projetos. "
        "Use para perguntas como: 'quem já trabalhou com Next.js?', "
        "'quem tem experiência em fintech?', 'quais devs front estão disponíveis?', "
        "'quem é mais experiente em projetos de saúde?'."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "tecnologia": {
                "type": "string",
                "description": "Nome da tecnologia (ex: 'Next.js', 'Flutter', 'Django')",
            },
            "setor": {
                "type": "string",
                "enum": ["e-commerce", "edtech", "saude", "fintech",
                         "institucional", "b2b-saas", "outros"],
            },
            "papel": {
                "type": "string",
                "enum": ["dev_front", "dev_back", "dev_full", "design",
                         "pm", "qa", "devops", "data"],
            },
            "nome_contem": {
                "type": "string",
                "description": "Busca parcial no nome (ex: 'Lucas')",
            },
            "status": {
                "type": "string",
                "enum": ["ativo", "inativo"],
                "description": "Omitir retorna todos (ativos e inativos)",
            },
            "ordenar_por": {
                "type": "string",
                "enum": ["projetos", "nome"],
                "default": "projetos",
            },
            "limite": {
                "type": "integer",
                "default": 10,
            },
        },
        "required": [],
    },
}

TOOL_PERFIL_MEMBRO = {
    "name": "perfil_membro",
    "description": (
        "Retorna o perfil completo de um membro específico: "
        "todos os projetos em que participou, tecnologias usadas, papéis exercidos e setores. "
        "Use quando o usuário pergunta sobre uma pessoa específica pelo nome."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "nome": {
                "type": "string",
                "description": "Nome (ou parte do nome) do membro",
            },
        },
        "required": ["nome"],
    },
}

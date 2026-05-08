"""
Tool: buscar_docs
=================

Busca semântica em propostas e post-mortems via similaridade de cosseno
sobre vetores TF-IDF.

Em produção isso seria pgvector. Aqui usamos numpy puro porque o volume
do MVP (147 chunks) cabe em memória sem problema.
"""

from __future__ import annotations

import pickle
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np

import config

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = config.DB_PATH
VECTORIZER_PATH = config.VECTORIZER_PATH

# Cache em memória
_cache: dict[str, Any] = {}


def _carregar_cache() -> dict[str, Any]:
    if "vectorizer" in _cache:
        return _cache

    with open(VECTORIZER_PATH, "rb") as f:
        vectorizer = pickle.load(f)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("""
        SELECT
            c.id, c.projeto_id, c.fonte, c.tipo_doc, c.chunk_texto, c.chunk_index,
            c.embedding,
            p.codigo, p.nome AS projeto_nome, p.setor, p.cliente
        FROM documentos_chunks c
        JOIN projetos p ON p.id = c.projeto_id
    """).fetchall()
    conn.close()

    embeddings = []
    metadados = []
    for r in rows:
        vec = np.frombuffer(r["embedding"], dtype=np.float32)
        embeddings.append(vec)
        metadados.append({
            "chunk_id": r["id"],
            "projeto_id": r["projeto_id"],
            "codigo": r["codigo"],
            "projeto_nome": r["projeto_nome"],
            "setor": r["setor"],
            "cliente": r["cliente"],
            "fonte": r["fonte"],
            "tipo_doc": r["tipo_doc"],
            "chunk_index": r["chunk_index"],
            "texto": r["chunk_texto"],
        })

    _cache["vectorizer"] = vectorizer
    _cache["embeddings"] = np.vstack(embeddings)  # (N, dim) já normalizados
    _cache["metadados"] = metadados
    return _cache


def buscar_docs(
    consulta: str,
    projeto_id: int | None = None,
    tipo_doc: str | None = None,
    setor: str | None = None,
    top_k: int = 5,
) -> dict[str, Any]:
    """
    Busca trechos de documentos por similaridade semântica.

    consulta: pergunta ou frase descritiva (em PT-BR)
    projeto_id: opcional, restringe a um projeto específico
    tipo_doc:   opcional, filtra por proposta/postmortem/etc
    setor:      opcional, filtra por setor do projeto
    top_k:      quantos trechos retornar
    """
    if not consulta or not consulta.strip():
        return {"trechos": [], "aviso": "consulta vazia"}

    cache = _carregar_cache()
    vectorizer = cache["vectorizer"]
    embeddings = cache["embeddings"]
    metadados = cache["metadados"]

    # Vetoriza a consulta com o mesmo vectorizer
    q_vec = vectorizer.transform([consulta]).toarray().astype(np.float32)[0]
    norma = np.linalg.norm(q_vec)
    if norma == 0:
        # Nenhum termo da query bate com o vocabulário
        return {
            "trechos": [],
            "aviso": "Nenhum termo da consulta foi encontrado no vocabulário da base.",
        }
    q_vec = q_vec / norma

    # cosine sim = produto interno (já que tudo está normalizado)
    sims = embeddings @ q_vec  # (N,)

    # Aplicar filtros zerando os sims dos chunks que não passam
    mask = np.ones(len(sims), dtype=bool)
    for i, m in enumerate(metadados):
        if projeto_id is not None and m["projeto_id"] != projeto_id:
            mask[i] = False
        if tipo_doc and m["tipo_doc"] != tipo_doc:
            mask[i] = False
        if setor and m["setor"] != setor:
            mask[i] = False

    sims_filtrados = np.where(mask, sims, -np.inf)

    # Top-k
    k = max(1, min(int(top_k or 5), 20))
    indices = np.argsort(sims_filtrados)[::-1][:k]

    trechos = []
    for idx in indices:
        score = float(sims_filtrados[idx])
        if score == -np.inf or score <= 0:
            continue
        m = metadados[idx]
        trechos.append({
            "score": round(score, 4),
            "codigo": m["codigo"],
            "projeto_nome": m["projeto_nome"],
            "cliente": m["cliente"],
            "setor": m["setor"],
            "tipo_doc": m["tipo_doc"],
            "fonte": m["fonte"],
            "chunk_index": m["chunk_index"],
            "texto": m["texto"],
        })

    return {
        "consulta": consulta,
        "filtros_aplicados": {
            "projeto_id": projeto_id,
            "tipo_doc": tipo_doc,
            "setor": setor,
        },
        "total_retornado": len(trechos),
        "trechos": trechos,
    }


TOOL_DEFINITION = {
    "name": "buscar_docs",
    "description": (
        "Busca semântica em propostas e post-mortems da base do CITi. "
        "Use para perguntas descritivas sobre como algo foi feito, lições aprendidas em texto livre, "
        "ou contexto narrativo de um projeto. Retorna trechos com referência ao projeto de origem. "
        "NÃO use para rankings ou agregações numéricas — para isso use query_projetos."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "consulta": {
                "type": "string",
                "description": (
                    "Pergunta ou frase declarativa rica em substantivos e termos técnicos. "
                    "Reescreva perguntas conversacionais para essa forma antes de chamar."
                ),
            },
            "projeto_id": {
                "type": "integer",
                "description": "Opcional: id de um projeto específico para limitar a busca",
            },
            "tipo_doc": {
                "type": "string",
                "enum": ["proposta", "ata", "postmortem", "contrato", "outro"],
            },
            "setor": {
                "type": "string",
                "enum": ["e-commerce", "edtech", "saude", "fintech",
                         "institucional", "b2b-saas", "outros"],
            },
            "top_k": {
                "type": "integer",
                "default": 5,
                "description": "Quantos trechos retornar (max 20)",
            },
        },
        "required": ["consulta"],
    },
}

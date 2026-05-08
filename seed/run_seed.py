"""
Seed do banco SQLite do CPI.

- Cria o schema
- Popula tecnologias, projetos, equipe, lições
- Gera documentos sintéticos (propostas + post-mortems) por projeto
- Faz chunking, calcula embeddings TF-IDF e salva em BLOB

Uso: python -m seed.run_seed
"""

import json
import pickle
import sqlite3
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

# Permitir rodar como módulo ou como script direto
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from seed.data_projetos import PROJETOS, TECNOLOGIAS
from seed.data_documentos import gerar_proposta, gerar_postmortem
from seed.data_membros import MEMBROS, PROJETO_MEMBROS

DB_PATH = ROOT / "data" / "cpi.db"
SCHEMA_PATH = ROOT / "db" / "schema.sql"
VECTORIZER_PATH = ROOT / "data" / "vectorizer.pkl"


def chunk_texto(texto: str, max_chars: int = 600, overlap: int = 80) -> list[str]:
    """
    Chunking simples por parágrafos, agrupando até max_chars.
    Para textos curtos como propostas, isso costuma render 3-6 chunks.
    """
    paragrafos = [p.strip() for p in texto.split("\n\n") if p.strip()]
    chunks = []
    atual = ""
    for p in paragrafos:
        if len(atual) + len(p) + 2 <= max_chars:
            atual = (atual + "\n\n" + p).strip() if atual else p
        else:
            if atual:
                chunks.append(atual)
            # se um parágrafo único é grande demais, quebra em pedaços
            if len(p) > max_chars:
                for i in range(0, len(p), max_chars - overlap):
                    chunks.append(p[i:i + max_chars])
                atual = ""
            else:
                atual = p
    if atual:
        chunks.append(atual)
    return chunks


def main() -> None:
    DB_PATH.parent.mkdir(exist_ok=True)
    print(f"→ Criando banco em {DB_PATH}")

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    # --- Schema ---
    print("→ Aplicando schema")
    cur.executescript(SCHEMA_PATH.read_text())

    # --- Tecnologias ---
    print(f"→ Inserindo {len(TECNOLOGIAS)} tecnologias")
    for nome, tipo in TECNOLOGIAS:
        cur.execute(
            "INSERT INTO tecnologias (nome, tipo) VALUES (?, ?)",
            (nome, tipo),
        )

    # mapa tech -> id
    tech_ids = {nome: tid for tid, nome in cur.execute("SELECT id, nome FROM tecnologias")}

    # --- Projetos + relacionamentos + lições ---
    print(f"→ Inserindo {len(PROJETOS)} projetos")
    chunks_para_vetorizar = []  # (projeto_id, fonte, tipo_doc, chunk_idx, texto)

    for p in PROJETOS:
        cur.execute(
            """
            INSERT INTO projetos (
                codigo, nome, cliente, setor, status, data_inicio, data_fim,
                tipo_contrato, valor_total_brl, valor_corrigido_brl,
                horas_estimadas, horas_reais, margem_percentual, resumo_escopo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                p["codigo"], p["nome"], p["cliente"], p["setor"], p["status"],
                p["data_inicio"], p.get("data_fim"), p["tipo_contrato"],
                p["valor_total_brl"], p.get("valor_corrigido_brl"),
                p.get("horas_estimadas"), p.get("horas_reais"),
                p.get("margem_percentual"), p["resumo_escopo"],
            ),
        )
        projeto_id = cur.lastrowid

        # Tecnologias
        for tech in p["tecnologias"]:
            if tech not in tech_ids:
                # adiciona tecnologia que apareceu no seed mas não tava na lista
                cur.execute(
                    "INSERT INTO tecnologias (nome, tipo) VALUES (?, 'outro')",
                    (tech,),
                )
                tech_ids[tech] = cur.lastrowid
            cur.execute(
                "INSERT INTO projeto_tecnologias (projeto_id, tecnologia_id) VALUES (?, ?)",
                (projeto_id, tech_ids[tech]),
            )

        # Equipe
        for papel, qtd in p["equipe"]:
            cur.execute(
                "INSERT INTO equipe_projeto (projeto_id, papel, quantidade) VALUES (?, ?, ?)",
                (projeto_id, papel, qtd),
            )

        # Lições
        for cat, desc, impacto in p["licoes"]:
            cur.execute(
                "INSERT INTO licoes_aprendidas (projeto_id, categoria, descricao, impacto) VALUES (?, ?, ?, ?)",
                (projeto_id, cat, desc, impacto),
            )

        # Documentos sintéticos
        proposta = gerar_proposta(p)
        postmortem = gerar_postmortem(p)
        for i, ch in enumerate(chunk_texto(proposta)):
            chunks_para_vetorizar.append((projeto_id, "proposta.txt", "proposta", i, ch))
        for i, ch in enumerate(chunk_texto(postmortem)):
            chunks_para_vetorizar.append((projeto_id, "postmortem.txt", "postmortem", i, ch))


    # --- Membros ---
    print(f"→ Inserindo {len(MEMBROS)} membros")
    for nome, papel, status in MEMBROS:
        cur.execute(
            "INSERT INTO membros (nome, papel_principal, status) VALUES (?, ?, ?)",
            (nome, papel, status),
        )
    membro_ids = {nome: mid for mid, nome in cur.execute("SELECT id, nome FROM membros")}

    # --- Vínculo projeto_membros ---
    projeto_codigos = {cod: pid for pid, cod in cur.execute("SELECT id, codigo FROM projetos")}
    total_pm = 0
    for codigo, equipe in PROJETO_MEMBROS.items():
        pid = projeto_codigos.get(codigo)
        if not pid:
            continue
        for nome, papel in equipe:
            mid = membro_ids.get(nome)
            if not mid:
                continue
            cur.execute(
                "INSERT OR IGNORE INTO projeto_membros (projeto_id, membro_id, papel) VALUES (?, ?, ?)",
                (pid, mid, papel),
            )
            total_pm += 1
    print(f"→ {total_pm} vínculos projeto_membros inseridos")

    print(f"→ Total de chunks a vetorizar: {len(chunks_para_vetorizar)}")

    # --- Vetorização TF-IDF ---
    print("→ Treinando vetorizador TF-IDF")
    textos = [c[4] for c in chunks_para_vetorizar]
    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),       # unigrama + bigrama
        max_features=5000,
        min_df=1,
        sublinear_tf=True,
    )
    matriz = vectorizer.fit_transform(textos).toarray().astype(np.float32)

    # normalizar pra cosine sim virar produto interno
    norms = np.linalg.norm(matriz, axis=1, keepdims=True)
    norms[norms == 0] = 1
    matriz = matriz / norms

    print(f"→ Inserindo {len(chunks_para_vetorizar)} chunks com embedding (dim={matriz.shape[1]})")
    for (projeto_id, fonte, tipo_doc, idx, texto), vec in zip(chunks_para_vetorizar, matriz):
        cur.execute(
            """
            INSERT INTO documentos_chunks (
                projeto_id, fonte, tipo_doc, chunk_texto, chunk_index,
                embedding, metadados
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                projeto_id, fonte, tipo_doc, texto, idx,
                vec.tobytes(),
                json.dumps({"dim": int(matriz.shape[1])}),
            ),
        )

    conn.commit()

    # Persiste o vetorizador para reuso na hora da query
    with open(VECTORIZER_PATH, "wb") as f:
        pickle.dump(vectorizer, f)
    print(f"→ Vetorizador salvo em {VECTORIZER_PATH}")

    # --- Stats finais ---
    print("\n=== STATS ===")
    for tabela in ["projetos", "tecnologias", "projeto_tecnologias",
                   "membros", "projeto_membros",
                   "equipe_projeto", "licoes_aprendidas", "documentos_chunks"]:
        n = cur.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]
        print(f"{tabela:25s}: {n}")

    conn.close()
    print("\n✓ Seed concluído.")


if __name__ == "__main__":
    main()

"""
Membros fictícios do CITi com papéis e distribuição pelos projetos.
Nomes brasileiros plausíveis. 18 membros no total — típico de uma EJ ativa.
Status 'inativo' simula rotatividade (membros que já saíram).
"""

# (nome, papel_principal, status)
MEMBROS = [
    # Devs full-stack (mais comuns em EJ)
    ("Lucas Andrade",       "dev_full",  "ativo"),
    ("Marina Ferreira",     "dev_full",  "ativo"),
    ("Rafael Oliveira",     "dev_full",  "ativo"),
    ("Beatriz Santos",      "dev_full",  "inativo"),   # saiu em 2024
    ("Thiago Nascimento",   "dev_full",  "inativo"),   # saiu em 2023

    # Devs front
    ("Camila Rocha",        "dev_front", "ativo"),
    ("Pedro Alves",         "dev_front", "ativo"),
    ("Isabela Lima",        "dev_front", "inativo"),   # saiu em 2024

    # Devs back
    ("Felipe Costa",        "dev_back",  "ativo"),
    ("Ana Carvalho",        "dev_back",  "ativo"),
    ("Gustavo Melo",        "dev_back",  "inativo"),   # saiu em 2023

    # Design
    ("Larissa Pereira",     "design",    "ativo"),
    ("Bruno Souza",         "design",    "inativo"),   # saiu em 2024

    # PMs
    ("Juliana Martins",     "pm",        "ativo"),
    ("Rodrigo Teixeira",    "pm",        "ativo"),
    ("Natália Gomes",       "pm",        "inativo"),   # saiu em 2023

    # QA / Devops / Data
    ("Diego Barbosa",       "qa",        "ativo"),
    ("Fernanda Castro",     "data",      "ativo"),
]

# Distribuição dos membros por projeto (codigo -> lista de (nome, papel))
# Respeitando datas e papéis disponíveis em cada período.
# Membros inativos participaram de projetos mais antigos.
PROJETO_MEMBROS = {
    # ── E-COMMERCE ────────────────────────────────────────────────────
    "CITi-2024-017": [
        ("Lucas Andrade",     "dev_full"),
        ("Beatriz Santos",    "dev_full"),   # ainda estava ativa
        ("Larissa Pereira",   "design"),
        ("Juliana Martins",   "pm"),
    ],
    "CITi-2023-009": [
        ("Thiago Nascimento", "dev_full"),
        ("Marina Ferreira",   "dev_full"),
        ("Bruno Souza",       "design"),
        ("Natália Gomes",     "pm"),
    ],
    "CITi-2025-003": [
        ("Camila Rocha",      "dev_front"),
        ("Pedro Alves",       "dev_front"),
        ("Felipe Costa",      "dev_back"),
        ("Ana Carvalho",      "dev_back"),
        ("Larissa Pereira",   "design"),
        ("Rodrigo Teixeira",  "pm"),
        ("Diego Barbosa",     "qa"),
    ],
    "CITi-2024-005": [
        ("Rafael Oliveira",   "dev_full"),
        ("Larissa Pereira",   "design"),
        ("Juliana Martins",   "pm"),
    ],
    "CITi-2023-014": [
        ("Thiago Nascimento", "dev_full"),
        ("Beatriz Santos",    "dev_full"),
        ("Bruno Souza",       "design"),
        ("Natália Gomes",     "pm"),
    ],
    "CITi-2025-009": [
        ("Pedro Alves",       "dev_front"),
        ("Felipe Costa",      "dev_back"),
        ("Ana Carvalho",      "dev_back"),
        ("Larissa Pereira",   "design"),
        ("Rodrigo Teixeira",  "pm"),
    ],
    "CITi-2024-022": [
        ("Lucas Andrade",     "dev_full"),
        ("Marina Ferreira",   "dev_full"),
        ("Larissa Pereira",   "design"),
        ("Juliana Martins",   "pm"),
    ],
    "CITi-2023-002": [
        ("Thiago Nascimento", "dev_full"),
        ("Gustavo Melo",      "dev_back"),
        ("Natália Gomes",     "pm"),
    ],

    # ── EDTECH ────────────────────────────────────────────────────────
    "CITi-2024-011": [
        ("Isabela Lima",      "dev_front"),
        ("Felipe Costa",      "dev_back"),
        ("Ana Carvalho",      "dev_back"),
        ("Bruno Souza",       "design"),
        ("Rodrigo Teixeira",  "pm"),
    ],
    "CITi-2023-018": [
        ("Beatriz Santos",    "dev_full"),
        ("Thiago Nascimento", "dev_full"),
        ("Bruno Souza",       "design"),
        ("Natália Gomes",     "pm"),
    ],
    "CITi-2025-001": [
        ("Camila Rocha",      "dev_front"),
        ("Felipe Costa",      "dev_back"),
        ("Ana Carvalho",      "dev_back"),
        ("Larissa Pereira",   "design"),
        ("Rodrigo Teixeira",  "pm"),
    ],
    "CITi-2024-029": [
        ("Pedro Alves",       "dev_front"),
        ("Gustavo Melo",      "dev_back"),
        ("Ana Carvalho",      "dev_back"),
        ("Juliana Martins",   "pm"),
        ("Diego Barbosa",     "qa"),
    ],
    "CITi-2023-021": [
        ("Marina Ferreira",   "dev_full"),
        ("Rafael Oliveira",   "dev_full"),
        ("Bruno Souza",       "design"),
        ("Natália Gomes",     "pm"),
    ],

    # ── SAÚDE ─────────────────────────────────────────────────────────
    "CITi-2024-008": [
        ("Lucas Andrade",     "dev_full"),
        ("Beatriz Santos",    "dev_full"),
        ("Larissa Pereira",   "design"),
        ("Juliana Martins",   "pm"),
    ],
    "CITi-2023-026": [
        ("Isabela Lima",      "dev_front"),
        ("Camila Rocha",      "dev_front"),
        ("Gustavo Melo",      "dev_back"),
        ("Felipe Costa",      "dev_back"),
        ("Bruno Souza",       "design"),
        ("Natália Gomes",     "pm"),
        ("Diego Barbosa",     "qa"),
    ],
    "CITi-2025-006": [
        ("Pedro Alves",       "dev_front"),
        ("Ana Carvalho",      "dev_back"),
        ("Felipe Costa",      "dev_back"),
        ("Larissa Pereira",   "design"),
        ("Rodrigo Teixeira",  "pm"),
    ],
    "CITi-2024-014": [
        ("Marina Ferreira",   "dev_full"),
        ("Larissa Pereira",   "design"),
        ("Juliana Martins",   "pm"),
    ],

    # ── FINTECH ───────────────────────────────────────────────────────
    "CITi-2024-019": [
        ("Camila Rocha",      "dev_front"),
        ("Isabela Lima",      "dev_front"),
        ("Felipe Costa",      "dev_back"),
        ("Ana Carvalho",      "dev_back"),
        ("Larissa Pereira",   "design"),
        ("Rodrigo Teixeira",  "pm"),
        ("Diego Barbosa",     "qa"),
    ],
    "CITi-2023-029": [
        ("Rafael Oliveira",   "dev_full"),
        ("Bruno Souza",       "design"),
        ("Natália Gomes",     "pm"),
    ],
    "CITi-2025-008": [
        ("Camila Rocha",      "dev_front"),
        ("Pedro Alves",       "dev_front"),
        ("Felipe Costa",      "dev_back"),
        ("Ana Carvalho",      "dev_back"),
        ("Larissa Pereira",   "design"),
        ("Rodrigo Teixeira",  "pm"),
    ],

    # ── INSTITUCIONAL ─────────────────────────────────────────────────
    "CITi-2024-002": [
        ("Rafael Oliveira",   "dev_full"),
        ("Larissa Pereira",   "design"),
    ],
    "CITi-2024-024": [
        ("Lucas Andrade",     "dev_full"),
        ("Larissa Pereira",   "design"),
    ],
    "CITi-2023-005": [
        ("Thiago Nascimento", "dev_full"),
        ("Bruno Souza",       "design"),
        ("Natália Gomes",     "pm"),
    ],
    "CITi-2025-002": [
        ("Marina Ferreira",   "dev_full"),
        ("Rafael Oliveira",   "dev_full"),
        ("Larissa Pereira",   "design"),
        ("Juliana Martins",   "pm"),
    ],
    "CITi-2024-026": [
        ("Lucas Andrade",     "dev_full"),
        ("Larissa Pereira",   "design"),
    ],

    # ── B2B SAAS ──────────────────────────────────────────────────────
    "CITi-2024-013": [
        ("Camila Rocha",      "dev_front"),
        ("Isabela Lima",      "dev_front"),
        ("Felipe Costa",      "dev_back"),
        ("Gustavo Melo",      "dev_back"),
        ("Bruno Souza",       "design"),
        ("Rodrigo Teixeira",  "pm"),
    ],
    "CITi-2023-024": [
        ("Beatriz Santos",    "dev_full"),
        ("Thiago Nascimento", "dev_full"),
        ("Bruno Souza",       "design"),
        ("Natália Gomes",     "pm"),
    ],
    "CITi-2025-007": [
        ("Pedro Alves",       "dev_front"),
        ("Ana Carvalho",      "dev_back"),
        ("Felipe Costa",      "dev_back"),
        ("Larissa Pereira",   "design"),
        ("Rodrigo Teixeira",  "pm"),
    ],

    # ── OUTROS ────────────────────────────────────────────────────────
    "CITi-2024-007": [
        ("Marina Ferreira",   "dev_full"),
        ("Larissa Pereira",   "design"),
        ("Juliana Martins",   "pm"),
    ],
    "CITi-2023-012": [
        ("Thiago Nascimento", "dev_full"),
        ("Beatriz Santos",    "dev_full"),
        ("Bruno Souza",       "design"),
        ("Natália Gomes",     "pm"),
    ],
}

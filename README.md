# CPI — CITi Project Intelligence (MVP local)

Implementação local do agente conversacional descrito na documentação. Roda 100% offline depois do seed, exceto pelas chamadas à API Anthropic (LLM). Não depende de Supabase, n8n nem serviços externos.

## Stack do MVP

| Componente | Produção (doc) | Neste MVP |
|---|---|---|
| Banco relacional | Postgres/Supabase | SQLite |
| Banco vetorial | pgvector | numpy + TF-IDF (em memória) |
| Embeddings | OpenAI/Voyage | TF-IDF do scikit-learn |
| Orquestração | n8n | Python puro com loop de tool calling |
| LLM | Claude Sonnet | Claude Sonnet (API Anthropic) |
| Interface | Chat web | CLI (`agent/chat.py`) |

A escolha do TF-IDF no lugar de embeddings densos é deliberada para o MVP: roda offline, sem download de modelos pesados, e para 30 projetos com poucos documentos por projeto a recuperação fica boa o suficiente. A migração para embeddings semânticos é trivial — só trocar a função de vetorização no `run_seed.py`.

## Estrutura

```
cpi/
├── db/
│   └── schema.sql              # schema SQLite (espelho do Postgres da doc)
├── seed/
│   ├── data_projetos.py        # 30 projetos mockados realistas
│   ├── data_documentos.py      # geradores de proposta + post-mortem
│   └── run_seed.py             # popula DB + vetoriza chunks
├── agent/
│   ├── tool_query_projetos.py  # tool de SQL estruturado
│   ├── tool_buscar_docs.py     # tool de RAG vetorial
│   ├── agent.py                # loop de tool calling Anthropic
│   └── chat.py                 # CLI interativo
├── tests/
│   ├── smoke_sem_api.py        # valida tools sem chamar LLM
│   └── run_casos_aceite.py     # 10 casos da seção 9.5 da doc
├── data/                       # gerado pelo seed: cpi.db, vectorizer.pkl
└── requirements.txt
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env        # preencha a chave do provider escolhido
python -m seed.run_seed
```

**Anthropic:** obtenha a chave em <https://console.anthropic.com/settings/keys> e defina `ANTHROPIC_API_KEY` no `.env`.

**Google Gemini:** obtenha a chave em <https://aistudio.google.com/app/apikey> e defina `GEMINI_API_KEY` no `.env`. Altere `LLM_PROVIDER=gemini`.

O seed:
- Cria `data/cpi.db` (SQLite) com schema completo
- Insere 30 projetos, 30 tecnologias, 100 vínculos de equipe, 28 lições
- Gera 60 documentos sintéticos (1 proposta + 1 post-mortem por projeto)
- Faz chunking, treina TF-IDF e salva 147 chunks vetorizados

## Uso

### Chat interativo

```bash
python -m agent.chat
```

Comandos no chat: `/reset` (limpa histórico), `/trace` (mostra tools usadas na última pergunta), `/sair`.

### Suite de aceite (10 casos)

```bash
python -m tests.run_casos_aceite
```

Roda os 10 casos da seção 9.5 da documentação e reporta taxa de sucesso. Critério de MVP: ≥ 90% de aprovação.

### Smoke test (sem API)

```bash
python -m tests.smoke_sem_api
```

Valida que as tools rodam sozinhas, sem custo de API. Útil pra debugar antes de gastar tokens.

## Como o agente decide a tool

O system prompt orienta o LLM a rotear pela natureza da pergunta:

| Tipo de pergunta | Tool |
|---|---|
| Quantitativa, ranking, contagem, filtro | `query_projetos` |
| Descritiva, "como fizemos X", lições em texto | `buscar_docs` |
| Precificação | `query_projetos` → `buscar_docs` |
| Cumprimento ou meta | nenhuma |
| Fora de escopo (clima, fato geral) | recusa educada |

A decisão é do LLM em runtime — não há roteamento hardcoded.

## Migração pra produção

Pontos onde o MVP é simplificado e o que muda no caminho pra produção descrita na doc:

1. **SQLite → Postgres**: schema é compatível, apenas `BLOB` vira `vector(N)`.
2. **TF-IDF → embedding semântico**: trocar `TfidfVectorizer` por chamada a `voyage-3` ou `text-embedding-3-small`. A interface da tool não muda.
3. **CLI → frontend**: o `CPIAgent` já expõe `perguntar()` retornando dict — basta envolver num endpoint HTTP (FastAPI) e plugar num front React ou no chat node do n8n.
4. **Em memória → IVFFlat**: pra escala (>10k chunks), trocar a busca exaustiva por `pgvector` com índice IVFFlat já está modelado no schema da doc.

## Decisões de design relevantes

- **Tool de SQL é declarativa, não SQL puro**: o LLM passa um dict de filtros, não uma query. Isso elimina injeção e dá controle total sobre o que pode ser consultado.
- **Sem alucinação numérica**: respostas com números só vêm do retorno das tools, nunca da memória do LLM. O system prompt reforça isso.
- **Cancelado e em_andamento têm tratamento explícito** no schema e nos templates de doc, evitando que o agente confunda valores estimados com realizados.
- **Trace explícito**: toda chamada de tool é logada no `trace`, visível pelo comando `/trace`. Auditoria fica trivial.

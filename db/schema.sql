-- =====================================================================
-- CPI — CITi Project Intelligence
-- Schema SQLite (adaptado do Postgres canônico da documentação)
-- =====================================================================

DROP TABLE IF EXISTS documentos_chunks;
DROP TABLE IF EXISTS licoes_aprendidas;
DROP TABLE IF EXISTS projeto_membros;
DROP TABLE IF EXISTS equipe_projeto;
DROP TABLE IF EXISTS projeto_tecnologias;
DROP TABLE IF EXISTS tecnologias;
DROP TABLE IF EXISTS membros;
DROP TABLE IF EXISTS projetos;

CREATE TABLE projetos (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo              TEXT UNIQUE NOT NULL,
    nome                TEXT NOT NULL,
    cliente             TEXT NOT NULL,
    setor               TEXT NOT NULL CHECK (setor IN (
                          'e-commerce','edtech','saude','fintech',
                          'institucional','b2b-saas','outros'
                        )),
    status              TEXT NOT NULL CHECK (status IN (
                          'concluido','cancelado','em_andamento','pausado'
                        )),
    data_inicio         TEXT NOT NULL,
    data_fim            TEXT,
    tipo_contrato       TEXT NOT NULL CHECK (tipo_contrato IN (
                          'fechado','hora','hibrido'
                        )),
    valor_total_brl     REAL NOT NULL,
    valor_corrigido_brl REAL,
    horas_estimadas     INTEGER,
    horas_reais         INTEGER,
    margem_percentual   REAL,
    resumo_escopo       TEXT NOT NULL,
    criado_em           TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_projetos_setor   ON projetos(setor);
CREATE INDEX idx_projetos_status  ON projetos(status);
CREATE INDEX idx_projetos_cliente ON projetos(cliente);

CREATE TABLE tecnologias (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    nome  TEXT UNIQUE NOT NULL,
    tipo  TEXT NOT NULL CHECK (tipo IN (
            'linguagem','framework','banco','infra','design','outro'
          ))
);

CREATE TABLE projeto_tecnologias (
    projeto_id    INTEGER NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
    tecnologia_id INTEGER NOT NULL REFERENCES tecnologias(id),
    PRIMARY KEY (projeto_id, tecnologia_id)
);

-- Mantida para compatibilidade (contagem de papéis sem nomes)
CREATE TABLE equipe_projeto (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    projeto_id  INTEGER NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
    papel       TEXT NOT NULL CHECK (papel IN (
                  'dev_front','dev_back','dev_full','design',
                  'pm','qa','devops','data'
                )),
    quantidade  INTEGER NOT NULL DEFAULT 1
);

-- Membros reais do CITi
CREATE TABLE membros (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nome            TEXT UNIQUE NOT NULL,
    papel_principal TEXT NOT NULL CHECK (papel_principal IN (
                      'dev_front','dev_back','dev_full','design',
                      'pm','qa','devops','data'
                    )),
    status          TEXT NOT NULL DEFAULT 'ativo' CHECK (status IN ('ativo','inativo')),
    criado_em       TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_membros_nome ON membros(nome);

-- Vínculo nominal: quem trabalhou em qual projeto e em qual papel
CREATE TABLE projeto_membros (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    projeto_id  INTEGER NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
    membro_id   INTEGER NOT NULL REFERENCES membros(id) ON DELETE CASCADE,
    papel       TEXT NOT NULL CHECK (papel IN (
                  'dev_front','dev_back','dev_full','design',
                  'pm','qa','devops','data'
                )),
    UNIQUE (projeto_id, membro_id)
);

CREATE INDEX idx_pm_membro  ON projeto_membros(membro_id);
CREATE INDEX idx_pm_projeto ON projeto_membros(projeto_id);

CREATE TABLE licoes_aprendidas (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    projeto_id  INTEGER NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
    categoria   TEXT NOT NULL CHECK (categoria IN (
                  'tecnica','comercial','gestao','cliente','prazo','design'
                )),
    descricao   TEXT NOT NULL,
    impacto     TEXT CHECK (impacto IN ('baixo','medio','alto'))
);

-- Para SQLite (sem pgvector), embedding guardado como BLOB serializado
-- A busca por similaridade é feita em Python (cosine sim com numpy)
CREATE TABLE documentos_chunks (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    projeto_id    INTEGER NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
    fonte         TEXT NOT NULL,
    tipo_doc      TEXT CHECK (tipo_doc IN (
                    'proposta','ata','postmortem','contrato','outro'
                  )),
    chunk_texto   TEXT NOT NULL,
    chunk_index   INTEGER NOT NULL,
    embedding     BLOB,
    metadados     TEXT
);

CREATE INDEX idx_chunks_projeto ON documentos_chunks(projeto_id);

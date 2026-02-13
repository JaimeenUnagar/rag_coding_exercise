-- Step 1: Enable pgvector (run once in Supabase SQL editor if not already enabled)
CREATE EXTENSION IF NOT EXISTS vector;

-- Step 2: Main chunks table
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id         TEXT PRIMARY KEY,
    document_id      TEXT NOT NULL,
    card_id          TEXT NOT NULL,
    issuer           TEXT NOT NULL,
    card_name        TEXT NOT NULL,
    category         TEXT NOT NULL,
    section          TEXT NOT NULL,
    source_url       TEXT NOT NULL,
    source_document  TEXT NOT NULL,
    page_number      INTEGER,
    effective_date   DATE NOT NULL,
    text             TEXT NOT NULL,
    chunk_index      INTEGER NOT NULL,
    token_count      INTEGER NOT NULL,
    ingested_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    embedding        vector(1536) NOT NULL
);

-- Step 3: Scalar indexes for filtered retrieval
CREATE INDEX IF NOT EXISTS chunks_card_id_idx  ON chunks (card_id);
CREATE INDEX IF NOT EXISTS chunks_issuer_idx   ON chunks (issuer);
CREATE INDEX IF NOT EXISTS chunks_category_idx ON chunks (category);
CREATE INDEX IF NOT EXISTS chunks_card_cat_idx ON chunks (card_id, category);

-- Step 4: IVFFlat vector index
-- IMPORTANT: Run this ONLY after all chunks have been inserted (~2000 chunks).
-- lists=45 is optimal for ~2000 vectors (sqrt(2000) ≈ 45).
-- Uncomment and run manually in Supabase SQL editor after run_embedding.py completes.
--
-- CREATE INDEX chunks_embedding_idx ON chunks
--     USING ivfflat (embedding vector_cosine_ops) WITH (lists = 45);

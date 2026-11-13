-- Retrieval index: page-anchored chunks with dense vectors.
CREATE TABLE IF NOT EXISTS chunks (
    id           bigserial PRIMARY KEY,
    document_id  uuid NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page         int  NOT NULL,
    chunk_idx    int  NOT NULL,
    text         text NOT NULL,
    embedding    vector(384),
    embed_model  text,
    UNIQUE (document_id, page, chunk_idx)
);
CREATE INDEX IF NOT EXISTS chunks_emb_idx ON chunks USING hnsw (embedding vector_cosine_ops);
